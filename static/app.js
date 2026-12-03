"use strict";
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="local-token"]').content;
const labels = {queued:'排隊中',running:'翻譯中',completed:'已完成',failed:'未完成',cancelled:'已停止',interrupted:'已中斷'};
const stages = {'Parse PDF and Create Intermediate Representation':'解析 PDF','DetectScannedFile':'檢查文字層','Parse Page Layout':'辨識頁面版面','Parse Table':'辨識表格','Parse Paragraphs':'整理段落','Parse Formulas and Styles':'辨識公式與樣式','Automatic Term Extraction':'整理術語','Translate Paragraphs':'翻譯文字','Typesetting':'調整排版','Add Fonts':'準備字型','Generate drawing instructions':'建構頁面','Subset font':'嵌入字型','Save PDF':'儲存 PDF'};
let activeId = null, polling = null, modelsReady = false, busy = false, previewPage = 1;
let runningJob = null;
let historyPage = 1, historyRequest = 0;
let historyView = {page: 1, pages: 1};
$('setup-title').textContent = '新工作設定';
const setupNote = document.createElement('p');
setupNote.className = 'hint';
setupNote.textContent = '這裡的設定只套用於新工作；目前工作的設定請看翻譯工作區。';
$('translate-form').before(setupNote);
const liveNotice = document.createElement('div');
liveNotice.className = 'live-notice'; liveNotice.hidden = true;
const liveText = document.createElement('span');
const liveButton = document.createElement('button');
liveButton.type = 'button'; liveButton.className = 'secondary'; liveButton.textContent = '查看進行中的翻譯';
liveNotice.append(liveText,liveButton);
$('job-state').before(liveNotice);
liveButton.addEventListener('click', () => {if (runningJob) selectJob(runningJob);});

function updateRunningNotice() {
  liveNotice.hidden = !runningJob || runningJob.id === activeId;
  if (!liveNotice.hidden) liveText.textContent = `目前顯示的是歷史結果。另有「${runningJob.filename}」正在翻譯：${runningJob.progress}%。`;
}

async function api(path, options = {}) {
  const response = await fetch(path, {...options, headers: {'X-Local-Token': token, ...(options.headers || {})}});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || '連線失敗，請稍後再試。');
  return data;
}
function showError(message) { $('form-error').textContent = message; $('form-error').hidden = !message; }
function setBusy(value) { busy = value; $('start').disabled = busy || !modelsReady; $('start').textContent = busy ? '文件翻譯中…' : '開始翻譯'; }
async function refreshModels() {
  $('refresh-models').disabled = true;
  try {
    const previous = $('model').value;
    const result = await api('/api/models');
    $('model').replaceChildren();
    for (const model of result.models) $('model').add(new Option(`${model.label || model.name} · ${model.size_gb} GB`, model.name));
    if (result.models.some(m => m.name === previous)) $('model').value = previous;
    modelsReady = result.models.length > 0;
    if (!modelsReady) $('model').add(new Option('請先在 Ollama 下載本機模型', ''));
    $('connection-dot').className = 'status-dot ' + (modelsReady ? 'online' : 'offline');
    $('connection-title').textContent = modelsReady ? 'Ollama 已連線' : '尚無可用模型';
    $('connection-detail').textContent = modelsReady ? `${result.models.length} 個本機模型可用` : '下載後請重新連線';
    showError('');
  } catch (error) {
    modelsReady = false;
    $('connection-dot').className = 'status-dot offline';
    $('connection-title').textContent = 'Ollama 尚未連線';
    $('connection-detail').textContent = '請啟動 Ollama 後重新連線';
    showError(error.message);
  } finally { $('refresh-models').disabled = false; setBusy(busy); }
}
function selectedFile() {
  const file = $('pdf-file').files[0];
  $('file-title').textContent = file ? file.name : '拖曳 PDF 到這裡';
  $('file-detail').textContent = file ? `${(file.size / 1024 / 1024).toFixed(1)} MB · 點擊更換檔案` : '或點擊選擇檔案';
}
$('pdf-file').addEventListener('change', selectedFile);
for (const event of ['dragenter','dragover']) $('dropzone').addEventListener(event, e => {e.preventDefault(); $('dropzone').classList.add('dragging');});
for (const event of ['dragleave','drop']) $('dropzone').addEventListener(event, e => {e.preventDefault(); $('dropzone').classList.remove('dragging');});
$('dropzone').addEventListener('drop', e => {
  if (e.dataTransfer.files.length) { const dt = new DataTransfer(); dt.items.add(e.dataTransfer.files[0]); $('pdf-file').files = dt.files; selectedFile(); }
});
$('refresh-models').addEventListener('click', refreshModels);
$('test-model').addEventListener('click', async () => {
  if (!$('model').value) return;
  $('test-model').disabled = true;
  $('test-result').hidden = false; $('test-result').textContent = '模型載入與翻譯測試中，首次載入可能需要一些時間…';
  try {
    const result = await api('/api/test', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        model: $('model').value,
        lang_in: $('lang-in').value,
        lang_out: $('lang-out').value,
      }),
    });
    $('test-result').textContent = result.text;
  }
  catch (error) { $('test-result').textContent = error.message; }
  finally { $('test-model').disabled = false; }
});
$('translate-form').addEventListener('submit', async e => {
  e.preventDefault(); showError('');
  const file = $('pdf-file').files[0];
  if (!file || !file.name.toLowerCase().endsWith('.pdf')) return showError('請選擇 PDF 檔案。');
  if (file.size > 100 * 1024 * 1024) return showError('PDF 不可超過 100 MB。');
  setBusy(true);
  try { const job = await api('/api/jobs', {method:'POST',body:new FormData($('translate-form'))}); selectJob(job); await refreshHistory(false, 1); }
  catch (error) { showError(error.message); setBusy(false); }
});
function renderJob(job) {
  $('empty-state').hidden = true; $('job-state').hidden = false;
  const missing = job.quality?.empty_paragraphs > 0;
  $('job-badge').className = 'pill ' + (missing ? 'failed' : job.status); $('job-badge').textContent = missing ? '疑似漏翻' : (labels[job.status] || job.status);
  $('job-filename').textContent = job.filename;
  const budget = job.max_output_tokens ? ` · 輸出上限 ${job.max_output_tokens.toLocaleString()} tokens` : '';
  const created = new Date(job.created).toLocaleString('zh-TW');
  const reasoning = job.reasoning ? ` · 推理${job.reasoning === 'enabled' ? '開啟' : '關閉'}` : '';
  $('job-meta').textContent = `${job.model} · 文件共 ${job.page_count} 頁 · ${job.pages ? '本次僅翻譯第 ' + job.pages + ' 頁' : '本次翻譯全部頁面'}${budget}${reasoning} · 建立於 ${created}`;
  $('job-stage').textContent = stages[job.stage] || (/^[\x00-\x7F]+$/.test(job.stage) ? '處理文件' : job.stage); $('job-percent').textContent = `${job.progress}%`; $('progress').value = job.progress;
  $('job-message').textContent = job.message;
  const running = ['queued','running'].includes(job.status);
  $('cancel').hidden = !running;
  $('job-logs').textContent = (job.logs || []).join('\n') || '尚無執行記錄。';
  if (job.status === 'failed') $('log-details').open = true;
  const outputs = job.outputs || [];
  const downloads = $('downloads');
  if (downloads.dataset.job !== job.id + job.status) {
    downloads.replaceChildren(); $('preview-select').replaceChildren();
    for (const output of outputs) {
      const name = output.kind === 'dual' ? '雙語對照 PDF' : '譯文 PDF';
      const a = document.createElement('a'); a.className = 'download-button'; a.href = output.url + '?download=1'; a.textContent = '下載' + name; downloads.append(a);
      const option = new Option(name, output.url);
      option.dataset.pages = output.pages;
      $('preview-select').add(option);
    }
    const dual = outputs.find(o => o.kind === 'dual');
    if (dual) $('preview-select').value = dual.url;
    previewPage = 1;
    if (outputs.length) renderPreview();
    else $('pdf-preview').removeAttribute('src');
    downloads.dataset.job = job.id + job.status;
  }
  $('preview-area').hidden = outputs.length === 0;
  return running;
}
function selectJob(job) {
  if (activeId !== job.id) $('log-details').open = false;
  activeId = job.id; localStorage.setItem('babeldoc-last-job', job.id);
  if (polling) clearTimeout(polling);
  polling = null;
  const running = renderJob(job);
  if (running) runningJob = job;
  else if (runningJob?.id === job.id) runningJob = null;
  updateRunningNotice();
  if (running) {setBusy(true); polling = setTimeout(pollJob, 1500);}
}
async function pollJob() {
  const id = activeId;
  try {
    const job = await api('/api/jobs/' + id);
    if (activeId !== id) return;
    const running = renderJob(job);
    await refreshHistory();
    if (running) polling = setTimeout(pollJob, 1800);
  } catch (error) {showError(error.message); polling = setTimeout(pollJob, 5000);}
}
$('cancel').addEventListener('click', async () => {
  if (!activeId) return;
  $('cancel').disabled = true;
  $('cancel').textContent = '停止與卸載中…';
  try {const job = await api(`/api/jobs/${activeId}/cancel`, {method:'POST'}); selectJob(job); await refreshHistory();}
  catch (error) {showError(error.message);}
  finally {$('cancel').disabled = false; $('cancel').textContent = '停止翻譯';}
});
function renderPreview() {
  const select = $('preview-select');
  const total = Number(select.selectedOptions[0]?.dataset.pages || 1);
  previewPage = Math.max(1,Math.min(total,previewPage));
  $('preview-page').textContent = `第 ${previewPage} / ${total} 頁`;
  $('previous-page').disabled = previewPage <= 1;
  $('next-page').disabled = previewPage >= total;
  $('preview-error').hidden = true;
  $('pdf-preview').src = select.value.replace('/files/','/preview/') + `/${previewPage}.png`;
}
$('preview-select').addEventListener('change', () => {previewPage = 1; renderPreview();});
$('previous-page').addEventListener('click', () => {previewPage--; renderPreview();});
$('next-page').addEventListener('click', () => {previewPage++; renderPreview();});
$('pdf-preview').addEventListener('error', () => {$('preview-error').hidden = false;});
async function refreshHistory(initial = false, page = historyPage) {
  historyPage = page;
  const requestId = ++historyRequest;
  const selectedId = activeId || (initial ? localStorage.getItem('babeldoc-last-job') : null);
  const query = new URLSearchParams({page: String(page)});
  if (selectedId) query.set('selected', selectedId);
  $('history').setAttribute('aria-busy', 'true');
  $('history-previous').disabled = true;
  $('history-next').disabled = true;
  try {
    const result = await api('/api/jobs?' + query);
    if (requestId !== historyRequest) return;
    historyPage = result.page;
    historyView = {page: result.page, pages: result.pages};
    renderHistory(result, initial);
  } catch (error) {
    if (requestId !== historyRequest) return;
    historyPage = historyView.page;
    throw error;
  } finally {
    if (requestId === historyRequest) {
      $('history').setAttribute('aria-busy', 'false');
      $('history-previous').disabled = historyView.page <= 1;
      $('history-next').disabled = historyView.page >= historyView.pages;
    }
  }
}
function renderHistory(result, initial) {
  const history = $('history'); history.replaceChildren();
  const running = result.active_job;
  runningJob = running || null;
  setBusy(Boolean(running));
  if (initial && !activeId && result.jobs.length) {
    const selected = running || result.selected_job || result.jobs[0];
    selectJob(selected);
  }
  const selected = [result.selected_job, running, ...result.jobs].find(j => j?.id === activeId);
  if (selected) renderJob(selected);
  updateRunningNotice();
  if (!result.jobs.length) {const p = document.createElement('p'); p.className = 'history-empty'; p.textContent = '完成的文件會顯示在這裡。'; history.append(p);}
  for (const job of result.jobs) {
    const row = document.createElement('div'); row.className = 'history-item';
    const button = document.createElement('button'); button.type = 'button';
    const title = document.createElement('strong'); title.textContent = job.filename;
    const info = document.createElement('small'); info.textContent = `${new Date(job.created).toLocaleString('zh-TW')} · ${job.model}`;
    button.append(title,info); button.addEventListener('click', () => selectJob(job));
    const missing = job.quality?.empty_paragraphs > 0;
    const badge = document.createElement('span'); badge.className = 'pill ' + (missing ? 'failed' : job.status); badge.textContent = missing ? '疑似漏翻' : (labels[job.status] || job.status);
    row.append(button,badge); history.append(row);
  }
  $('history-pagination').hidden = result.pages <= 1;
  $('history-total').textContent = '共 ' + result.total.toLocaleString() + ' 筆';
  $('history-page').textContent = `${result.page} / ${result.pages}`;
}
$('history-previous').addEventListener('click', () => {
  refreshHistory(false, historyView.page - 1).catch(error => showError(error.message));
});
$('history-next').addEventListener('click', () => {
  refreshHistory(false, historyView.page + 1).catch(error => showError(error.message));
});
Promise.all([refreshModels(),refreshHistory(true)]).catch(error => showError(error.message));
// A translation can be started in another tab while this tab displays an old
// result. Keep its status current without reloading or clearing the upload form.
setInterval(() => {
  if (!document.hidden) refreshHistory().catch(error => showError(error.message));
}, 10000);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) refreshHistory().catch(error => showError(error.message));
});
