# 專案署名與第三方元件

## 本專案

由 [CoffeeShark13](https://github.com/CoffeeShark13) 發起並規劃 Windows 本機 PDF 翻譯工具，由 OpenAI Codex 協助實作與驗證。這份儲存庫提供繁體中文網頁介面、Windows 安裝與啟動腳本、BabelDOC 與 Ollama 的串接、雙語 PDF 預覽及翻譯設定。整合程式採用 [GNU AGPL 3.0](LICENSE)。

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
