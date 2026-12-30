![Paper Translator｜本機 PDF 論文翻譯](docs/github-banner.png)

**繁體中文** · [English](README.en.md)

# BabelDOC + Ollama 本機 PDF 翻譯

這是由 [CoffeeShark13](https://github.com/CoffeeShark13) 發起的獨立 Windows 整合專案，以 [funstory-ai/BabelDOC](https://github.com/funstory-ai/BabelDOC) 0.8.1 作為 PDF 處理與排版引擎，透過 [Ollama](https://ollama.com/) 執行 [Google DeepMind 的 Gemma 4](https://deepmind.google/models/gemma/) 等本機模型來翻譯文字。

一次選取多篇論文，在自己的電腦上依序翻譯。每份文件都會輸出譯文 PDF 和雙語對照 PDF，可在繁體中文工作台預覽、放大和下載。首次安裝可以先試 `gemma4:e2b-it-qat`。已下載 Gemma 4 12B 的使用者也可以選擇 64K 翻譯專用設定。

**[下載 Windows x64 正式版安裝檔](https://github.com/CoffeeShark13/babeldoc-ollama-local/releases/latest/download/BabelDOC-Local-install-x64.exe)** · [版本說明與原始碼](https://github.com/CoffeeShark13/babeldoc-ollama-local/releases/latest)

## 從舊版更新

**使用 v1.0.0 或更早版本的朋友**，請先等手上的翻譯完成，再下載上方 Windows 安裝檔，沿用原本的安裝資料夾和 Ollama 模式執行一次覆蓋更新。無需先解除安裝。

從 v1.1.0 開始，每位使用者都能透過右上角的「軟體更新」檢查本專案的 GitHub 正式版，不需要 Git 或 GitHub 帳號。安裝版預設每天首次開啟工作台時檢查一次，可在同一個視窗關閉。偏好儲存在目前的瀏覽器。檢查時會連線至 GitHub，不會傳送 PDF、檔名或譯文。

有新版時，等佇列完成或取消剩餘工作，按「下載並開啟安裝精靈」。程式會從本專案的 GitHub Releases 下載完整安裝檔，核對大小及 SHA-256，驗證通過才會開啟精靈。依提示完成後重新開啟程式。程式內更新會沿用安裝路徑、Ollama 模式、文件與歷史紀錄，並在現有環境完整時重用 Ollama 及模型。若檢查失敗，也能手動下載同一份安裝檔。

原始碼版預設手動檢查版本。若當初是用 Git 複製專案，請先關閉服務，在專案資料夾執行下列指令。這會取得目前分支的更新，可能包含尚未發行的變更。

```powershell
git pull --ff-only
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
```

若當初下載的是 ZIP，可從正式版頁面下載新版 Source code，保留原有 `runtime` 資料夾，更新原始碼後再執行 `setup.ps1`。

## Windows 首次安裝

### 使用安裝精靈

從 [GitHub Releases](https://github.com/CoffeeShark13/babeldoc-ollama-local/releases) 下載 `BabelDOC-Local-install-x64.exe`，執行後依精靈操作。安裝介面提供繁體中文、英文及隨 Windows 設定切換的亮色／深色樣式。

安裝檔內含 Python 和 PDF 翻譯套件。精靈預設選擇「共用主機 Ollama」，會從 PATH、Windows 安裝登錄資訊和標準安裝位置偵測既有 Ollama，並顯示執行檔位置。找到時會沿用，沒有安裝時會下載並執行 Ollama 官方安裝程式，預設位置為 `%LOCALAPPDATA%\Programs\Ollama`，也可以在精靈裡選擇其他資料夾。完成後開啟新的 PowerShell，即可使用 `ollama pull 模型名稱` 下載其他模型，回到網頁更新模型清單即可使用。

共用模式的模型目錄預設為 `%USERPROFILE%\.ollama\models`，由 Ollama 服務的 `OLLAMA_MODELS` 設定決定。也可在精靈改選「本工具專屬 Ollama 和模型目錄」。工作台右上角的 Ollama 連線狀態按鈕會顯示目前模式、連線端點、執行檔和依環境設定推定的模型目錄。若正在執行的 Ollama 使用其他啟動環境，請以該服務的設定為準。

精靈會視需要啟動 Microsoft Visual C++ x64 安裝程式，並自動下載 `gemma4:e2b-it-qat`、字型及 PDF 版面模型。下載 Ollama 時會比對官方發行檔的 SHA-256。模型下載完成後會進行一次簡短的模型回應測試。需要網路連線及至少 12 GB 可用空間，下載時間依網路和電腦效能而異。Microsoft 執行階段的安裝可能要求管理員授權或重新開機。

完成後，雙擊桌面的 **BabelDOC Local** 圖示，或從開始功能表開啟。桌面程式會啟動本機服務並開啟翻譯網頁，系統匣圖示提供「開啟翻譯介面」和「結束程式」。關閉瀏覽器分頁後，仍可從系統匣重新開啟介面。

若資源下載中斷，可執行 **Repair BabelDOC Local** 接續準備模型與字型，或重新執行安裝程式。安裝檔尚未取得程式碼簽章，Smart App Control 開啟的電腦仍可能封鎖原生元件，詳見故障排除。

### 從原始碼安裝

1. 從 GitHub 選 **Code → Download ZIP**。確認來源後，如果 ZIP 檔的 **內容** 有 **解除封鎖** 選項，可以先套用一次，再解壓縮。打開含有 `setup.ps1` 的資料夾。
2. 安裝 [Python 3.12（64 位元）](https://www.python.org/downloads/windows/) 和 [Ollama for Windows](https://ollama.com/download/windows)。安裝 Python 時勾選 **Add python.exe to PATH**，再開啟新的 PowerShell 視窗。

   Ollama 也可以在 PowerShell 執行以下指令安裝，完成後重新開啟 PowerShell：

   ```powershell
   irm https://ollama.com/install.ps1 | iex
   ```

3. 在專案資料夾開啟 PowerShell，執行以下指令：

   ```powershell
   python --version
   powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
   ollama pull gemma4:e2b-it-qat
   ```

   安裝腳本會在資料夾內建立 `.venv` 並安裝依賴。若 Windows 將下載的腳本標記為網際網路檔案，確認來源後，可在 `setup.ps1` 的檔案內容中按「解除封鎖」，再執行上面的指令。第一次安裝和取得模型、字型等資源時需要網路。
4. 模型下載完成、指令執行結束後，雙擊 `start.cmd` 開啟網頁，選擇 `gemma4:e2b-it-qat` 並按「測試模型」，再用一份 PDF 試翻第 1 頁。也可以選擇已下載的其他本機模型。

## 開啟與關閉

1. 安裝版可雙擊桌面的 **BabelDOC Local** 圖示。原始碼版雙擊此資料夾的 **start.cmd**，會啟動本機服務並開啟瀏覽器。
2. 開啟 **http://127.0.0.1:7860**。
3. 選擇本機模型，可先按「測試模型」。
4. 拖曳或選取一份以上的 PDF，選擇來源和目標語言。可先試單頁，確認用詞和版面。指定的頁碼會套用到本批每一份 PDF。
5. 選擇左右並排或交替頁面，可選擇開啟「譯文校對」，按「開始翻譯」。翻譯中也能繼續「加入佇列」，新設定只套用到新送出的文件。
6. 在「最近翻譯」選擇已結束的工作，可查看設定及執行記錄。完成的文件能切換預覽、翻頁、放大與下載。右上角可切換亮色和深色模式。

如需確認主機共用的 Ollama 執行檔位置，可在新的 PowerShell 執行 `(Get-Command ollama).Source`。可透過 `$env:OLLAMA_MODELS` 查看此終端的模型目錄設定，沒有設定時通常使用 `$env:USERPROFILE\.ollama\models`。網頁的「Ollama 連線與位置」也會顯示本工具的連線設定。

安裝版可在系統匣的 **BabelDOC Local** 圖示按右鍵，選「結束程式」。原始碼版使用期間請保留 `start.cmd` 開啟的命令視窗，關閉該視窗或按 Ctrl+C 可停止。兩種方式也都可以使用 `stop.cmd`，結束本次啟動的網頁服務、翻譯和由本工具代開的 Ollama。若開啟工具前 Ollama 已在執行，會繼續運作。桌面程式退出或被結束後，其擁有的翻譯子程序會一併結束。

## 移除

安裝版可在 Windows **設定 → 應用程式 → 已安裝的應用程式** 移除 **BabelDOC Local**，或從開始功能表開啟 **Uninstall BabelDOC Local**，也可以執行程式目錄的 `unins000.exe`。解除安裝前會先停止本工具的服務，再移除 Python、PDF 翻譯套件、專屬 Ollama 和捷徑。

解除安裝時，選「是」會一併永久刪除 `%LOCALAPPDATA%\BabelDOC Local` 裡的模型、翻譯紀錄、譯文、字型快取及日誌，完成完整移除。選「否」則保留這份資料，之後重新安裝可繼續使用。執行前請先下載想保留的譯文。無人值守解除安裝可加上 `/VERYSILENT /PURGEDATA=1` 以明確要求刪除資料。

共用模式下，BabelDOC 的資料清除範圍是上面的專案資料夾。若主機 Ollama 是這次由 BabelDOC 代為安裝，解除安裝時會另外詢問是否移除 Ollama，預設選「否」以便之後繼續使用。選「是」會開啟 Ollama 官方解除安裝視窗，您可以在該視窗決定是否刪除模型。若是沿用原有 Ollama，其生命周期由主機管理。無人值守解除安裝需另加 `/REMOVEOLLAMA=1`，才會移除代裝的主機 Ollama；此模式會保留共用模型。

原始碼版的移除方式如下。

1. 先下載想保留的譯文，關閉 `start.cmd` 的命令視窗。如果是沒有保留命令視窗的舊版，先執行舊資料夾裡的 `stop.cmd`；如當時是由工具代開 Ollama 且日誌仍被占用，再結束該 Ollama 程序。
2. 等視窗關閉後，從檔案總管刪除這份專案資料夾。`.venv`、`logs` 和 `runtime` 都在資料夾內；刪除也會移除本工具保存的翻譯歷史及快取。系統的 Python、另行安裝的 Ollama 和它已下載的模型保存在各自的位置。

## 本機連線與資料

- GUI 固定監聽 `127.0.0.1:7860`，沒有公開分享或自動建立 tunnel 的功能。
- 原始碼版和安裝版的共用模式使用 `http://127.0.0.1:11434/v1`。專屬模式使用 `http://127.0.0.1:11435/v1`，模型保存在 `%LOCALAPPDATA%\BabelDOC Local\models`。啟動器會檢查服務的本機監聽位址，專屬模式另會確認程序來自該安裝目錄。
- 僅列出已下載的本機模型，排除雲端模型別名。若需要啟動 Ollama，啟動器只對新啟動的程序設定 `OLLAMA_NO_CLOUD=1`。
- 對 API 請求檢查本機來源、Host 及隨機 token，不開放 CORS。這不是多人伺服器，也不是對同一台電腦上其他程式的完整隔離。
- 原始 PDF、譯文、工作檔與執行記錄保存在 `runtime/jobs/<工作編號>/`，不自動刪除。
- BabelDOC 模型、字型、字元資料與翻譯快取保存在 `runtime/home/.cache/babeldoc/`。首次處理缺少的資源時會連外下載，不能宣稱從安裝開始就完全離線。
- 共用模式使用主機 Ollama 的模型目錄，其他工具和 PowerShell 下載的模型也能使用。專屬模式將模型下載至本工具的資料目錄。
- 啟動器在已有 `gemma4:12b` 時建立獨立的 `gemma4:12b-pdf64k` 設定，使用 65,536-token 上下文及 50,000-token 生成上限，不修改原本 `gemma4:12b`。設定檔是 `modelfiles/gemma4-pdf64k.Modelfile`，不重複下載模型權重。
- 網頁不使用 CDN、外部字型或第三方分析工具。

## 翻譯選項與限制

- 每份 PDF 上限 100 MB。多份文件依加入順序處理，同一時間只翻譯一份，減少 GPU 記憶體競爭。上傳有誤的文件會留在選取清單，修正後再送出即可。單一工作失敗時，會接著處理下一份。
- 「翻譯佇列」顯示正在處理及等待中的工作。等待中的文件可按右側的 × 取消，不會卸載正在翻譯的模型。「最近翻譯」每頁顯示 5 筆已結束的工作，背景更新時會保留目前頁碼。
- 按「停止翻譯」會先結束該工作的翻譯程序，再透過 Ollama API 卸載該工作使用的模型，釋放模型記憶體。介面會顯示卸載是否完成。停止後可重新送出文件開始新工作。
- 預設英文翻成繁體中文，可切換其他語言。
- 頁碼可留白，或輸入 `1-3`、`1,3,5-8`。指定頁碼時輸出只包含所選頁面。
- 每次輸出一份譯文 PDF，以及一份雙語 PDF。左右並排是整頁並排，交替模式是原文頁與譯文頁交替，並非逐段穿插。
- 自動術語擷取預設關閉，避免額外模型請求。翻譯快取開啟。重要文件應對照原文確認。
- **初譯**會依來源和目標語言建立提示，將原文依段落分批。過長的段落優先沿句界或空白切分，保留公式標記，並在分段時附上有限的前後文。推理預設關閉，避免思考過程用完回覆額度。程式會檢查回覆是否被截斷、段落編號與標記是否完整，必要時關閉推理重試或縮小批次。
- **譯文校對**預設關閉。開啟後，同一個本機模型會在獨立請求中比對原文與初譯，校對時關閉推理。若校對批次超過額度，程式會按段落分開重試。若仍無法校對、標記不完整或校對改動數字，會保留初譯並提示。這會增加處理時間，也不能保證全篇術語完全一致。
- 同一論文段落、64K 上下文、50,000-token 生成上限、temperature=0 的本機比較中：關閉推理在 277 個生成 tokens 內完成中文並保留全部引用標記；使用 Gemma 4 預設推理則用完 50,000 個生成 tokens，`finish_reason=length`，正式譯文仍為空。因此保留關閉推理作為目前可正常輸出譯文的預設。這是特定模型與設定的觀察，不能推論所有推理模型都如此。
- 「進階設定」提供每次輸出上限 2,048、4,096、8,192、10,000、16,384 或 50,000（預設）tokens。一般模型使用最多 8,192 tokens 上下文，專用設定最多 65,536，並受模型公布的上限限制。`translation_guard.py` 以 UTF-8 位元組保守估算輸入成本，每批原文最多 3,072 位元組，較小的上下文或輸出額度會再縮小批次。實際 `num_predict` 依設定、段落大小和剩餘上下文取較小值。快取會區分推理、校對及上限設定。
- 輸出後檢查 BabelDOC 段落追蹤記錄；若檢查到長段落的空譯文或單段翻譯失敗，GUI 會標示「疑似漏翻」。這是空譯文檢查，不保證所有語意、引用、圖片及表格文字均完整翻譯。
- BabelDOC 的版面模型使用 ONNX Runtime；Ollama 負責語言模型推論。排版品質依 PDF 而異。
- 掃描文件依 BabelDOC 的 OCR 偵測能力處理；純圖片且沒有可用文字層的 PDF 可能需要先 OCR，不保證所有掃描 PDF 都能翻譯。
- 密碼保護文件需先解除密碼。未知來源的 PDF 仍應審慎處理；沒有為 PDF 解析建立 OS 沙箱。

## 安裝與版本

`setup.ps1` 以獨立的 `.venv` 安裝套件。主要套件固定於 `requirements.txt`，完整環境版本記錄於 `requirements.lock.txt`。Windows 安裝以 Python 3.12 驗證。

安裝使用官方 PyPI Windows wheel（含 Rust 擴充）。`worker.py` 轉接 BabelDOC CLI 和進度事件。升級 BabelDOC 前需重新測試此轉接。

若 ONNX Runtime 無法載入，可執行 `.venv\Scripts\python.exe worker.py --check-runtime` 檢查。部分 Anaconda 環境內附較舊的 MSVC C++ runtime，因此翻譯子程序會預先載入 Windows System32 中的 runtime。ONNX Runtime 固定於已測試的 1.23.2。

## 故障排除

- **無法連線 Ollama**：先開啟 Ollama，再於網頁按「重新連線」。
- **清單沒有 `gemma4:e2b-it-qat`**：執行 `ollama pull gemma4:e2b-it-qat`。下載完成後，回到網頁按「重新連線」。
- **啟動失敗**：先看啟動視窗顯示的錯誤。可在專案資料夾以 PowerShell 執行 `Get-Content -LiteralPath .\logs\gui.log -Tail 30` 查看詳細訊息。若錯誤寫明 7860 被占用，可用 `netstat -ano -p tcp | Select-String ':7860\s'` 查詢占用的 PID。
- **PyMuPDF 載入 `_extra` 時顯示「找不到指定的模組」**：PyMuPDF 官方文件指出，這可能是缺少 `MSVCP140.dll`。使用本專案的 Windows x64 環境時，請從 [Microsoft 官方頁面](https://learn.microsoft.com/zh-tw/cpp/windows/latest-supported-vc-redist/) 安裝或修復 **Visual C++ v14 Redistributable（x64）**。依安裝程式提示完成後，在原始碼版的專案資料夾執行 `.\.venv\Scripts\python.exe -c "import pymupdf; print(pymupdf.VersionBind)"`。如果印出版本號，再開啟 `start.cmd`。[PyMuPDF 安裝疑難排解](https://pymupdf.readthedocs.io/en/latest/installation.html#problems-after-installation)
- **Windows 顯示「應用程式控制原則已封鎖此檔案」**：若載入 `_mupdf` 時出現此訊息，Windows 已擋住 PyMuPDF 的原生元件，BabelDOC 也需要這個元件。在受學校或公司管理的電腦，請將錯誤交給 IT 檢查 `CodeIntegrity → Operational` 的事件 3077，確認可用的安裝方式。若是個人電腦的 Smart App Control 封鎖，目前這份安裝包可能無法在該原則下執行。更換 Ollama 模型或解除 ZIP 的下載標記無法處理這類封鎖。[Microsoft 應用程式控制事件說明](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations)
- **Windows 封鎖 `chardet` 的 `magic` 模組**：請使用新版 `setup.ps1` 安裝。新版使用上游提供的 [chardet 7.7.0 純 Python 套件](https://pypi.org/project/chardet/7.7.0/#files)，並在安裝時檢查 BabelDOC 翻譯程序能否載入。
- **翻譯失敗**：展開網頁的「執行記錄」，或查看對應工作資料夾的 `translation.log`。先測試 1 頁、確認模型可用。
- **中斷**　重新整理或關閉網頁分頁不會中斷翻譯。離開桌面程式或關機會中斷目前工作，需要重新送出這一份 PDF。已加入佇列但還沒開始的文件，會在下次啟動時依序執行。
- **查閱舊結果**　在「最近翻譯」按檔名可開啟工作詳情，包含當次使用的模型、語言、頁碼、輸出上限及推理設定。關閉詳情即可查看目前佇列。
- **預覽沒有顯示**：預覽由本機將輸出 PDF 逐頁轉成圖片，可切換頁面；如載入失敗，使用下載按鈕以本機閱讀器開啟。

## 授權與上游

本 GUI 以 [AGPL 3.0](LICENSE) 發布。開發協助、上游作者、相依套件與授權資訊見 [專案署名與第三方元件](CREDITS.md)。

- [BabelDOC 上游原始碼與授權](https://github.com/funstory-ai/BabelDOC)
- [Ollama 上游原始碼與授權](https://github.com/ollama/ollama)
- [Gemma 4 E2B IT QAT 模型資訊](https://ollama.com/library/gemma4:e2b-it-qat)
- [Gemma 4 12B 模型資訊](https://ollama.com/library/gemma4:12b)
