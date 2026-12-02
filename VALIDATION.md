# 部署驗證記錄

日期：2026-12-02（Asia/Taipei）

## 環境

- Windows、Python 3.12.4（既有 Anaconda 提供 Python，套件安裝於專案 `.venv`）
- NVIDIA GeForce RTX 5090，32 GB VRAM
- BabelDOC 0.8.1 官方 Windows wheel，與提供的原始碼壓縮檔版本相同
- Ollama 0.40.19，使用實際下載的 `gemma4:12b`
- 完整套件版本：`requirements.lock.txt`

## 實際翻譯

以自製的一頁英文 PDF 測試，包含標題、三段正文、`E = mc^2` 及矩形圖形。

- Gemma 4 12B 的文字測試回傳繁體中文。
- 左右並排：輸出 1 頁雙語 PDF（頁面寬度為原稿兩倍），以及 1 頁譯文。
- 交替頁面：輸出 2 頁雙語 PDF，以及 1 頁譯文。
- 以 API 下載並重新開啟輸出，確認含中文字、頁數與頁面尺寸符合選項。
- 透過 GUI 的檔案選擇器上傳，按開始翻譯，觀察到 100% 完成及可用的下載按鈕。
- 以 Poppler 和 PyMuPDF 渲染左右對照輸出，檢查中文字、段落、公式與圖形可讀，未見明顯重疊或缺字。
- 瀏覽器內建 PDF iframe 顯示空白，因此改為本機渲染 PNG 預覽。實際在 GUI 檢查了左右對照、交替模式下一頁、中文頁面顯示。

測試資料及完整報告保存在 `runtime/test-fixtures/`、`runtime/integration-report.json`。這些是示範文件，不是對所有 PDF 的相容性保證。首次翻譯會執行模型推論；重複文件可使用翻譯快取，因此本次重複測試時間不可直接當作新文件的速度估計。

## 本機連線與自動檢查

實際讀取 Windows TCP 監聽狀態：

| 服務 | 監聽位址 |
| --- | --- |
| 網頁 GUI | `127.0.0.1:7860` |
| Ollama | `127.0.0.1:11434` |

未建立防火牆入站規則、路由器轉發、公開網址或開機自動啟動。

`python -m unittest discover -s tests -p test_app.py -q`：15 項測試通過，包含來源、Host、token、非本機位址、上傳內容、密碼文件、頁碼、雲端模型別名、單一工作限制、停止排隊工作、輸出存取及圖片預覽頁碼驗證。

`python -m pip check`：無相依性錯誤。

`node --check static/app.js`：通過。

## 已處理的相容性問題

Anaconda 內附的 MSVC runtime 為 14.29，Windows System32 內已有 14.50。直接載入 ONNX Runtime 會發生 Windows access violation；僅替換 ONNX 版本無法解決。翻譯 worker 先明確載入 System32 的現有 MSVC DLL 後，可正常匯入並完成模型推論。此修正只作用於子程序，未覆寫 DLL 或修改系統及 Anaconda。

## 驗證範圍

沒有執行完整資安稽核、惡意 PDF 模糊測試、長文件壓力測試、掃描 PDF 相容性測試，或翻譯品質評分。PDF 解析程序沒有 OS 層級沙箱。同機程式仍可存取檔案與本機服務。

## 2026-12-02 後續修正

- 實際論文輸出發現部分正文維持英文；段落追蹤資料顯示多段正式譯文為空。重測同一段落時，舊設定回應 `finish_reason=length`、生成 2,048 tokens、正式內容長度為 0，推理欄位有內容。關閉推理後同段正常輸出中文。
- GUI 現在會檢查較長英文段落的空譯文並標示「疑似漏翻」；不將 PDF 產生成功等同於所有段落均翻譯成功。
- 新增輸出上限選項，依使用者偏好預設為 50,000 tokens；SDK 請求的 `max_tokens` 確實由轉接程式覆寫，並加入快取參數。
- 建立共用既有模型權重的 `gemma4:12b-pdf64k`。`/api/show` 確認 `num_ctx=65536`、`num_predict=50000`；實際載入後 `/api/ps` 也回報 `context_length=65536`，原 `gemma4:12b` 設定保留。
- 使用新設定重翻論文第 4 頁，8 段受檢查文字沒有空譯文，輸出包含 1,624 個中文字。這是完整性回歸檢查，不是全篇翻譯準確度評分。
- 25 項自動測試通過，包含 Windows 記錄檔鎖定時的重試／備份、輸出上限、推理模式與空譯文檢查。GUI 已確認預設顯示 50,000 tokens、64K 翻譯專用模型，並可切換推理模式。
- 推理比較結果保存在 `runtime/pdf-review/reasoning-comparison-50k.json`。同段、同模型、temperature=0、50,000-token 上限：關閉推理耗時約 1.7 秒，生成 277 tokens，正式內容有 345 個中文字且保留引用標記；開啟預設推理耗時約 179 秒，生成 50,000 tokens，`finish_reason=length`，正式內容仍為空。比較只支持此設定下關閉推理能完整輸出，不能視為完整翻譯準確度評分。
