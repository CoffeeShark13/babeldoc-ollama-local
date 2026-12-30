"use strict";

const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="local-token"]').content;
const labels = {queued:'排隊中', running:'翻譯中', completed:'已完成', failed:'未完成', cancelled:'已停止', interrupted:'已中斷'};
const stages = {
  'Parse PDF and Create Intermediate Representation':'解析 PDF', DetectScannedFile:'檢查文字層',
  'Parse Page Layout':'辨識頁面版面', 'Parse Table':'辨識表格', 'Parse Paragraphs':'整理段落',
  'Parse Formulas and Styles':'辨識公式與樣式', 'Automatic Term Extraction':'整理術語',
  'Translate Paragraphs':'翻譯文字', Typesetting:'調整排版', 'Add Fonts':'準備字型',
  'Generate drawing instructions':'建構頁面', 'Subset font':'嵌入字型', 'Save PDF':'儲存 PDF',
};
const languages = Object.fromEntries(Array.from($('lang-in').options, option => [option.value, option.text]));
const dateFormat = new Intl.DateTimeFormat('zh-TW',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false});
let modelsReady = false, testing = false, uploading = false, files = [];
let active = null, recent = null, waiting = [], historyPage = 1, pages = 1, jobRequest = 0;
let previewPage = 1, selectedId = null, previewKey = null, pollTimer, toastTimer;
let updateState = null, updateTimer, updateRequest = 0;
const cancelling = new Set();

function loadPref(key) {
  try { return localStorage.getItem('babeldoc-' + key); } catch { return null; }
}
function savePref(key, value) {
  try { localStorage.setItem('babeldoc-' + key, value); } catch { /* Storage may be disabled. */ }
}
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $('theme').title = theme === 'dark' ? '切換亮色模式' : '切換深色模式';
  $('theme').setAttribute('aria-label', $('theme').title);
}
setTheme(loadPref('theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
$('theme').onclick = () => {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  setTheme(theme);
  savePref('theme', theme);
};
for (const close of document.querySelectorAll('.close')) {
  close.onclick = () => close.closest('dialog').close();
}
function element(tag, className, text) {
  const result = document.createElement(tag);
  if (className) result.className = className;
  if (text !== undefined) result.textContent = text;
  return result;
}
function icon(name, size = 18) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  const use = document.createElementNS(svg.namespaceURI,'use');
  svg.setAttribute('width',size);
  svg.setAttribute('height',size);
  svg.setAttribute('aria-hidden','true');
  svg.classList.add('icon');
  use.setAttribute('href','/static/icons.svg#' + name);
  svg.append(use);
  return svg;
}
function closeButton(description, action) {
  const button = element('button','plain square');
  button.type = 'button';
  button.title = description;
  button.setAttribute('aria-label',description);
  button.append(icon('close',17));
  button.onclick = action;
  return button;
}
async function api(path, options = {}) {
  const response = await fetch(path, {...options, headers:{'X-Local-Token':token, ...options.headers}});
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || '連線失敗，請稍後再試。');
  return data;
}
function showError(message) {
  $('form-error').textContent = message;
  $('form-error').hidden = !message;
}
function toast(message) {
  clearTimeout(toastTimer);
  $('toast').textContent = message;
  $('toast').hidden = false;
  toastTimer = setTimeout(() => { $('toast').hidden = true; }, 4200);
}
const isUpdating = () => ['downloading','installing'].includes(updateState?.state);
const busy = () => Boolean(active || waiting.length);
function controls() {
  $('start').disabled = uploading || !modelsReady || testing || isUpdating();
  if (!uploading) {
    $('start-label').textContent = isUpdating() ? '正在更新程式' : (busy() ? '加入佇列' : '開始翻譯') +
      (files.length > 1 ? '（' + files.length + ' 份）' : '');
  }
  $('test-model').disabled = !modelsReady || testing || busy() || uploading || isUpdating();
  $('test-model').title = busy() ? '請等翻譯佇列完成再測試模型' : '';
  $('update-install').disabled = busy() || uploading || testing || isUpdating();
  $('reset').disabled = uploading;
  $('pdf-file').disabled = uploading;
  $('clear-files').disabled = uploading;
}
function clearTest() { $('test-result').hidden = true; }
async function refreshModels(reset = false) {
  $('refresh-models').disabled = $('reconnect').disabled = true;
  clearTest();
  const previous = reset ? null : ($('model').value || loadPref('model'));
  try {
    const result = await api('/api/models');
    $('model').replaceChildren();
    for (const model of result.models) {
      $('model').add(new Option((model.label || model.name) + ' · ' + model.size_gb + ' GB', model.name));
    }
    if (result.models.some(m => m.name === previous)) $('model').value = previous;
    modelsReady = result.models.length > 0;
    if (!modelsReady) $('model').add(new Option('請先在 Ollama 下載本機模型', ''));
    $('connection-title').textContent = modelsReady ? 'Ollama 已連線' : '尚無可用模型';
    $('connection-detail').textContent = modelsReady ? result.models.length + ' 個本機模型可用' : '下載模型後請重新連線。';
    showError('');
  } catch (error) {
    modelsReady = false;
    $('model').replaceChildren(new Option('請啟動 Ollama 後重新連線',''));
    $('connection-title').textContent = 'Ollama 尚未連線';
    $('connection-detail').textContent = error.message;
    showError(error.message);
  } finally {
    $('connection-dot').className = 'dot ' + (modelsReady ? 'online' : 'offline');
    $('refresh-models').disabled = $('reconnect').disabled = false;
    controls();
  }
}
$('connection').onclick = () => $('ollama-info').showModal();
$('reconnect').onclick = $('refresh-models').onclick = () => refreshModels();
$('model').onchange = () => { savePref('model',$('model').value); clearTest(); };
$('lang-in').onchange = $('lang-out').onchange = clearTest;
$('swap').onclick = () => {
  const source = $('lang-in').value;
  $('lang-in').value = $('lang-out').value;
  $('lang-out').value = source;
  clearTest();
};
$('test-model').onclick = async () => {
  testing = true;
  controls();
  $('test-result').hidden = false;
  $('test-result').textContent = '正在載入模型並測試翻譯…';
  try {
    const result = await api('/api/test', {method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({model:$('model').value, lang_in:$('lang-in').value, lang_out:$('lang-out').value})});
    $('test-result').textContent = result.text || '模型沒有回傳譯文，請改用其他模型。';
  } catch (error) { $('test-result').textContent = error.message; }
  finally { testing = false; controls(); }
};

function showFiles() {
  $('selection').hidden = files.length === 0;
  $('file-count').textContent = '已選擇 ' + files.length + ' 份文件';
  $('file-list').replaceChildren();
  for (const file of files) {
    const item = element('li');
    const name = element('span','',file.name);
    name.title = file.name;
    const remove = closeButton('移除 ' + file.name, () => {
      files = files.filter(f => f !== file);
      showFiles();
    });
    remove.disabled = uploading;
    item.append(icon('file',16), name, element('small','',(file.size / 1048576).toFixed(1) + ' MB'), remove);
    $('file-list').append(item);
  }
  controls();
}
function addFiles(incoming) {
  if (uploading) return;
  const errors = [];
  for (const file of incoming) {
    if (!/\.pdf$/i.test(file.name) || !file.size || file.size > 100 * 1048576) {
      errors.push(file.name + ' 需要是非空白且不超過 100 MB 的 PDF。');
    } else if (!files.some(f => f.name === file.name && f.size === file.size && f.lastModified === file.lastModified)) {
      files.push(file);
    }
  }
  $('pdf-file').value = '';
  showError(errors.join('\n'));
  showFiles();
}
$('pdf-file').onchange = e => addFiles(e.target.files);
for (const event of ['dragenter','dragover','dragleave','drop']) {
  $('dropzone').addEventListener(event, e => {
    e.preventDefault();
    $('dropzone').classList.toggle('dragging',event === 'dragenter' || event === 'dragover');
    if (event === 'drop') addFiles(e.dataTransfer.files);
  });
}
$('clear-files').onclick = () => { files = []; showFiles(); showError(''); };
$('reset').onclick = () => {
  $('translate-form').reset();
  $('advanced').open = false;
  clearTest();
  savePref('model','');
  $('clear-files').click();
  refreshModels(true);
};
$('translate-form').onsubmit = async event => {
  event.preventDefault();
  if (uploading || !modelsReady || isUpdating()) return;
  if (!files.length) { $('pdf-file').click(); return; }
  if ($('lang-in').value === $('lang-out').value) return showError('請選擇不同的原文和目標語言。');
  showError('');
  const settings = new FormData(event.currentTarget);
  settings.set('pages',settings.get('pages').replace(/[，、]/g,',').replace(/[–—－]/g,'-'));
  const pending = [...files], errors = [];
  uploading = true;
  showFiles();
  try {
    for (const [index, file] of pending.entries()) {
      $('start-label').textContent = '正在加入 ' + (index + 1) + ' / ' + pending.length;
      settings.set('file',file);
      try {
        const job = await api('/api/jobs',{method:'POST',body:settings});
        files = files.filter(f => f !== file);
        recent = job;
        if (index === 0) refreshJobs(1).catch(() => {});
      } catch (error) { errors.push(file.name + ' · ' + error.message); }
    }
  } finally {
    uploading = false;
    showFiles();
    showError(errors.join('\n'));
    if (pending.length > errors.length) {
      toast('已加入 ' + (pending.length - errors.length) + ' 份文件，將依序翻譯。');
      refreshJobs(1).catch(error => showError(error.message));
    }
  }
};
function applyBadge(badge, job) {
  const warning = job.quality?.guard_failures || job.quality?.empty_paragraphs;
  const fallback = job.quality?.proofread_fallbacks;
  badge.className = 'pill ' + (warning || fallback ? 'warning' : job.status);
  badge.textContent = warning ? '疑似漏翻' : fallback ? '部分保留初譯' : (labels[job.status] || job.status);
}
function info(job) {
  return [languages[job.lang_in] && languages[job.lang_out] ? languages[job.lang_in] + ' → ' + languages[job.lang_out] : '',
    job.pages ? '第 ' + job.pages + ' 頁' : job.page_count + ' 頁', job.model, job.proofread ? '含校對' : ''].filter(Boolean).join(' · ');
}
function jobText(job, tag, description) {
  const text = element(tag,'flex-text');
  text.append(element('strong','',job.filename),element('small','',description));
  text.title = job.filename;
  if (tag === 'button') text.onclick = () => openDetail(job);
  return text;
}
function renderHistory(result) {
  pages = result.pages;
  historyPage = result.page;
  $('no-history').hidden = !!result.jobs.length;
  $('history-total').textContent = '共 ' + result.total.toLocaleString() + ' 筆';
  $('history-pagination').hidden = result.pages <= 1;
  $('history-page').textContent = result.page + ' / ' + result.pages;
  $('history-previous').disabled = historyPage <= 1;
  $('history-next').disabled = historyPage >= pages;
  // Preserve focus and clicks when only the running document has changed.
  const key = JSON.stringify(result.jobs.map(j => [j.id, j.status, j.message]));
  if ($('history').dataset.key === key) return;
  $('history').dataset.key = key;
  const rows = result.jobs.map(job => {
    const button = element('button','history-row');
    button.dataset.id = job.id;
    const badge = element('span');
    applyBadge(badge,job);
    const description = dateFormat.format(new Date(job.created)) + ' · ' + info(job);
    button.append(element('span','pdf-icon','PDF'),jobText(job,'span',description),badge,icon('right',17));
    button.onclick = () => openDetail(job);
    return button;
  });
  const focused = document.activeElement?.dataset.id;
  $('history').replaceChildren(...rows);
  if (focused) rows.find(row => row.dataset.id === focused)?.focus({preventScroll:true});
}
function renderCurrent(job) {
  $('empty-state').hidden = Boolean(job || waiting.length);
  $('current').hidden = !job;
  if (!job) return;
  const running = job.status === 'running';
  const stopping = cancelling.has(job.id);
  $('job-filename').textContent = $('job-filename').title = job.filename;
  $('job-meta').textContent = info(job);
  applyBadge($('job-badge'),job);
  $('progress-area').hidden = !running;
  const stage = stages[job.stage] || (/[\u4e00-\u9fff]/.test(job.stage) ? job.stage : '處理文件');
  $('job-stage').textContent = job.proofread && stage === '翻譯文字' ? '翻譯與校對' : stage;
  $('progress').value = job.progress;
  $('job-percent').textContent = job.progress + '%';
  $('job-message').textContent = job.message;
  $('cancel').hidden = !running;
  $('cancel').disabled = stopping;
  $('cancel').textContent = stopping ? '停止與卸載中…' : '停止翻譯';
  $('cancel').onclick = () => stopJob(job);
  $('job-detail').onclick = $('open-preview').onclick = () => openDetail(job);
  $('open-preview').hidden = !job.outputs?.length;
}
function renderWaiting() {
  const total = waiting.length + Number(Boolean(active));
  $('queue-count').textContent = total;
  $('queue-caption').textContent = total ? (active ? '1 份翻譯中 · ' : '') + waiting.length + ' 份等待中' : '依加入順序逐份翻譯';
  const key = waiting.map(j => j.id + (cancelling.has(j.id) ? '-' : '')).join(',');
  if ($('queue-list').dataset.key === key) return;
  $('queue-list').dataset.key = key;
  $('queue-list').replaceChildren(...waiting.map(job => {
    const row = element('div','waiting-row');
    const cancel = closeButton('取消排隊 ' + job.filename, () => stopJob(job));
    cancel.disabled = cancelling.has(job.id);
    row.append(element('span','position',job.queue_position),jobText(job,'button',info(job)),element('span','pill queued','排隊中'),cancel);
    return row;
  }));
}
async function stopJob(job) {
  if (cancelling.has(job.id)) return;
  cancelling.add(job.id);
  renderWaiting();
  if (active?.id === job.id) renderCurrent(active);
  try {
    const result = await api('/api/jobs/' + job.id + '/cancel', {method:'POST',
      headers:{'Content-Type':'application/json'}, body:JSON.stringify({expected_status:job.status})});
    toast(result.message);
  } catch (error) { toast(error.message); }
  finally {
    cancelling.delete(job.id);
    refreshJobs().catch(error => showError(error.message));
  }
}
async function refreshJobs(page = historyPage) {
  const serial = ++jobRequest;
  clearTimeout(pollTimer);
  const query = new URLSearchParams({page:String(page),history:'finished'});
  const trackedId = selectedId || active?.id || recent?.id;
  if (trackedId) query.set('selected',trackedId);
  try {
    const result = await api('/api/jobs?' + query);
    if (serial !== jobRequest) return;
    const lastId = active?.id || recent?.id;
    active = result.active_job;
    waiting = result.queue;
    const fresh = [result.selected_job,active,...result.jobs];
    const finished = fresh.find(job => job?.id === lastId);
    if (finished && !['queued','running'].includes(finished.status)) recent = finished;
    else if (active || waiting.length || recent?.status === 'queued') recent = null;
    renderHistory(result);
    renderCurrent(active || recent);
    renderWaiting();
    const selected = fresh.find(job => job?.id === selectedId);
    if (selected && $('detail').open) renderDetail(selected);
    controls();
    if (updateState) updateNotice();
  } finally {
    if (serial === jobRequest) pollTimer = setTimeout(poll, busy() ? 1800 : 10000);
  }
}
function poll() {
  if (!document.hidden) refreshJobs().catch(error => toast(error.message));
}
document.addEventListener('visibilitychange',poll);
$('history-previous').onclick = () => refreshJobs(Math.max(1,historyPage-1)).catch(error => toast(error.message));
$('history-next').onclick = () => refreshJobs(Math.min(pages,historyPage+1)).catch(error => toast(error.message));

function openDetail(job) {
  selectedId = job.id;
  previewKey = null;
  $('log-details').open = job.status === 'failed';
  $('detail').showModal();
  renderDetail(job);
  $('detail').scrollTop = 0;
  if (['queued','running'].includes(job.status)) poll();
}
$('detail').onclose = () => {
  selectedId = null;
  $('pdf-preview').removeAttribute('src');
};
function renderDetail(job) {
  $('detail-file').textContent = job.filename;
  applyBadge($('detail-badge'),job);
  const meta = [info(job),job.layout === 'alternating' ? '交替頁面' : '左右並排',
    job.max_output_tokens ? '上限 ' + job.max_output_tokens.toLocaleString() + ' tokens' : '',
    job.reasoning === 'enabled' ? '模型預設推理' : '關閉推理',
    job.quality?.proofread_segments ? '已校對 ' + job.quality.proofread_segments + ' 個片段' : '',
    new Date(job.created).toLocaleString('zh-TW')];
  $('detail-meta').textContent = meta.filter(Boolean).join(' · ');
  $('detail-message').textContent = job.message;
  $('job-logs').textContent = (job.logs || []).join('\n') || '尚無執行記錄。';
  const key = job.id + job.status;
  if (key === previewKey) return;
  previewKey = key;
  const outputs = job.outputs || [];
  $('downloads').replaceChildren();
  $('preview-select').replaceChildren();
  $('preview-area').hidden = $('downloads').hidden = !outputs.length;
  if (!outputs.length) return;
  for (const output of outputs) {
    const name = output.kind === 'dual' ? '雙語對照 PDF' : '譯文 PDF';
    const link = element('a',output.kind === 'dual' ? 'primary compact' : 'secondary');
    link.href = output.url + '?download=1';
    link.append(icon('download',16), '下載' + name);
    $('downloads').append(link);
    const option = new Option(name,output.url);
    option.dataset.pages = output.pages;
    $('preview-select').add(option);
  }
  const dual = outputs.find(o => o.kind === 'dual');
  if (dual) $('preview-select').value = dual.url;
  $('pdf-preview').parentElement.classList.remove('zoomed');
  renderPreview(1);
}
function renderPreview(page) {
  const select = $('preview-select');
  const total = Number(select.selectedOptions[0]?.dataset.pages || 1);
  previewPage = Math.max(1,Math.min(total,page));
  $('preview-page').textContent = '第 ' + previewPage + ' / ' + total + ' 頁';
  $('previous-page').disabled = previewPage <= 1;
  $('next-page').disabled = previewPage >= total;
  $('preview-error').hidden = true;
  $('pdf-preview').parentElement.scrollTo(0,0);
  $('pdf-preview').src = select.value.replace('/files/','/preview/') + '/' + previewPage + '.png';
}
$('preview-select').onchange = () => renderPreview(1);
$('previous-page').onclick = () => renderPreview(previewPage-1);
$('next-page').onclick = () => renderPreview(previewPage+1);
$('zoom').onclick = () => $('pdf-preview').parentElement.classList.toggle('zoomed');
$('pdf-preview').onerror = () => { $('preview-error').hidden = false; };

function updateNotice() {
  const {state, installed} = updateState;
  if (state === 'available' && installed && (busy() || uploading || testing)) {
    $('update-notice').textContent = '請等所有翻譯、上傳及模型測試完成後再更新。';
  } else if (installed) {
    $('update-notice').textContent = '更新會沿用安裝位置與 Ollama 模式，保留文件和翻譯紀錄。安裝檔尚未簽章。';
  } else {
    $('update-notice').textContent = '原始碼版提供版本檢查。請先停止服務，再更新原始碼並執行 setup.ps1。';
  }
}
function renderUpdate(state) {
  updateState = state;
  const downloading = state.state === 'downloading';
  const available = state.state === 'available';
  const checking = state.state === 'checking';
  const running = checking || isUpdating();
  const previouslySeen = loadPref('available-for') === state.current_version;
  const notify = available || (previouslySeen && !['current','downloading','installing'].includes(state.state));
  $('update-dot').hidden = !notify;
  $('update-label').textContent = notify ? '有新版本' : '軟體更新';
  $('update-status').textContent = (available ? 'v' + state.latest_version + ' · ' : '') + state.message;
  $('update-progress').hidden = !downloading;
  if (downloading && state.total) {
    const percent = Math.floor(state.downloaded * 100 / state.total);
    $('update-progress').value = percent;
    $('update-status').textContent += ' ' + percent + '%';
  }
  $('update-install').hidden = !(available && state.installed);
  $('update-check').disabled = running;
  $('update-check').textContent = checking ? '檢查中…' : '檢查更新';
  controls();
  updateNotice();
  if (running) updateTimer = setTimeout(() => update('status'),state.state === 'installing' ? 3000 : 850);
}
async function update(action) {
  const serial = ++updateRequest;
  clearTimeout(updateTimer);
  $('update-error').hidden = true;
  const status = action === 'status';
  try {
    const result = await api('/api/updates' + (status ? '' : '/' + action),{method:status ? 'GET' : 'POST'});
    if (serial !== updateRequest) return;
    if (['current','available'].includes(result.state)) {
      savePref('available-for',result.state === 'available' ? result.current_version : '');
      savePref('last-check',new Date().toDateString());
    }
    renderUpdate(result);
    return result;
  } catch (error) {
    if (serial !== updateRequest) return;
    $('update-error').textContent = updateState?.state === 'installing' ? '服務已關閉，請在精靈完成後重新開啟程式。' : error.message;
    $('update-error').hidden = false;
    $('update-check').disabled = false;
    if (isUpdating() && updateState.state !== 'installing') updateTimer = setTimeout(() => update('status'),3500);
  }
}
$('auto-update').onchange = () => {
  savePref('auto-update',String($('auto-update').checked));
  if ($('auto-update').checked && !isUpdating()) update('check');
};
$('update-open').onclick = $('version').onclick = async () => {
  $('updates').showModal();
  const result = await update('status');
  if (result?.state === 'idle') update('check');
};
$('update-check').onclick = () => update('check');
$('update-install').onclick = () => {
  $('update-install').disabled = true;
  update('install').finally(controls);
};
async function initUpdates() {
  const state = await update('status');
  if (!state) return;
  const preference = loadPref('auto-update');
  $('auto-update').checked = preference === null ? state.installed : preference === 'true';
  if (state.state === 'idle' && $('auto-update').checked && loadPref('last-check') !== new Date().toDateString()) {
    update('check');
  }
}
refreshModels();
refreshJobs().catch(error => showError(error.message));
initUpdates();
