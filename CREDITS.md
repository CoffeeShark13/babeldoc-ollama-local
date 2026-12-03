# 專案署名與第三方元件

## 本專案

由 [CoffeeShark13](https://github.com/CoffeeShark13) 發起並規劃 Windows 本機 PDF 翻譯工具，由 OpenAI Codex 協助實作與驗證。這份儲存庫提供繁體中文網頁介面、Windows 安裝與啟動腳本、BabelDOC 與 Ollama 的串接、雙語 PDF 預覽及翻譯設定。整合程式採用 [GNU AGPL 3.0](LICENSE)。

應用程式圖示與 GitHub README 橫幅由專案發起者提供，分別保存於 `static/app-icon.png` 與 `docs/github-banner.png`。Windows 多尺寸圖示由所提供的圖片轉換格式產生。

## 主要上游

| 元件 | 上游開發者 | 在本專案中的用途 | 上游授權與來源 |
| --- | --- | --- | --- |
| BabelDOC 0.8.1 | funstory.ai 與 BabelDOC 貢獻者，套件作者與維護者為 awwaawwa | PDF 版面分析、段落擷取與譯文排版 | [原始碼與 AGPL 3.0 授權](https://github.com/funstory-ai/BabelDOC)，[PyPI 套件](https://pypi.org/project/BabelDOC/0.8.1/) |
| Ollama | Ollama 專案的開發者與貢獻者 | 在使用者電腦上執行語言模型並提供本機 API | [原始碼](https://github.com/ollama/ollama)，[MIT 授權](https://github.com/ollama/ollama/blob/main/LICENSE) |
| Gemma 4 E2B IT QAT、Gemma 4 12B | Google DeepMind | 可選的本機翻譯模型，README 首次安裝使用 E2B IT QAT | [模型卡與 Apache 2.0 授權](https://gemma.ai/models/gemma-4/model-card/)，Ollama 模型頁 [E2B IT QAT](https://ollama.com/library/gemma4:e2b-it-qat)、[12B](https://ollama.com/library/gemma4:12b) |

此儲存庫包含整合程式和安裝設定。安裝腳本從 PyPI 取得 BabelDOC 與 Python 相依套件，使用者另行安裝 Ollama 並下載模型權重。`gemma4:12b-pdf64k` 是本專案提供的 Ollama 執行設定，使用既有的 Gemma 4 12B 模型權重。

## 其他直接使用的 Python 元件

| 元件 | 來源與維護者 | 在本專案中的用途 |
| --- | --- | --- |
| Flask、Werkzeug | [Pallets 專案](https://github.com/pallets) | 網頁應用框架與 HTTP 處理 |
| Waitress | [Zope Foundation 與貢獻者，由 Pylons Project 維護](https://github.com/Pylons/waitress) | 本機網頁服務 |
| ONNX Runtime | [Microsoft 與貢獻者](https://github.com/microsoft/onnxruntime) | 執行 BabelDOC 的 PDF 版面辨識模型 |
| PyMuPDF | [Artifex 與貢獻者](https://github.com/pymupdf/PyMuPDF) | 讀取 PDF 與渲染頁面預覽 |
| HTTPX | [Encode 與貢獻者](https://github.com/encode/httpx) | 向本機 Ollama 傳送 HTTP 請求 |
| psutil | [Giampaolo Rodolà 與貢獻者](https://github.com/giampaolo/psutil) | 檢查並管理本機程序 |
| OpenAI Python SDK | [OpenAI 與貢獻者](https://github.com/openai/openai-python) | 由 BabelDOC 呼叫 Ollama 的相容 API |

完整的 Python 套件與版本見 [requirements.lock.txt](requirements.lock.txt)。各第三方元件依其上游授權提供。

Windows 安裝版內含 [Python Software Foundation 的 CPython 內嵌發行包](https://www.python.org/downloads/release/python-31317/)，其授權位於 `python/LICENSE.txt`。安裝與解除安裝程式使用 [Jordan Russell、Martijn Laan 與貢獻者的 Inno Setup](https://jrsoftware.org/inno-setup) 建置。

安裝精靈可沿用主機 Ollama，或下載 [Ollama v0.40.19 官方 Windows 安裝程式／獨立套件](https://github.com/ollama/ollama/releases/tag/v0.40.19)。Ollama 的 MIT 授權另附於 `packaging/Ollama-LICENSE.txt`，下載包內的第三方授權保留於 Ollama 的 `lib/ollama`。模型由 Ollama 官方模型庫下載，回傳的模型授權在共用模式保存於 BabelDOC 資料夾的 `licenses/Gemma-LICENSE.txt`，專屬模式保存於模型目錄的 `Gemma-LICENSE.txt`。Visual C++ 執行階段透過 Microsoft 官方且帶有效 Microsoft 簽章的安裝程式提供。

繁體中文安裝語系使用 [Inno Setup 官方儲存庫的 ChineseTraditional.isl](https://github.com/jrsoftware/issrc/blob/main/Files/Languages/ChineseTraditional.isl)，原譯者署名保留於檔案開頭。
