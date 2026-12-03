# 對應原始碼與建置

本工具整合程式依 GNU AGPL 3.0 提供。每個 GitHub Release 的 Source code 包含該安裝版的整合程式、安裝設定和建置腳本。相同 Release 另提供官方的 `babeldoc-0.8.1.tar.gz`、`pymupdf-1.28.2.tar.gz` 及 `mupdf-1.28.2-source.tar.gz`，供下載者取得安裝包所使用的對應原始碼。

- BabelDOC 0.8.1 的原始碼與建置說明位於其官方原始碼封裝。[PyPI 發行版](https://pypi.org/project/BabelDOC/0.8.1/)
- PyMuPDF 1.28.2 的原始碼封裝包含建置腳本。[PyPI 發行版](https://pypi.org/project/PyMuPDF/1.28.2/)
- MuPDF 1.28.2 引擎來源使用 PyMuPDF 建置腳本指定的官方封裝。[MuPDF 原始碼](https://mupdf.com/downloads/archive/mupdf-1.28.2-source.tar.gz)
- Ollama 使用官方 Windows v0.40.19 套件，授權為 MIT。原始碼可從該版本頁面取得。[Ollama v0.40.19](https://github.com/ollama/ollama/releases/tag/v0.40.19)
- 其他 Python 套件的版本記錄於 `requirements.lock.txt`，各套件的授權檔保留於 `python/Lib/site-packages` 內。

## 建置 Windows 安裝程式

準備 Windows x64、Python、Inno Setup 6.7.4、Windows .NET Framework 內附的 C# 編譯器，以及網路連線。在專案資料夾執行以下 PowerShell 指令，將編譯器路徑換成實際安裝位置。

```powershell
.\packaging\build-installer.ps1 -Compiler 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
```

腳本會驗證官方 CPython 3.13.17 內嵌發行包、安裝鎖定的 Windows 套件、以 `packaging/DesktopLauncher.cs` 和提供的圖示建置桌面啟動程式、驗證 Microsoft Visual C++ 安裝程式的簽章、檢查 PDF worker 和 GUI 匯入，然後產生 `runtime/installer/BabelDOC-Local-install-x64.exe`。

精靈執行時，可沿用主機 Ollama，或以固定的官方 Ollama 發行 URL 和 SHA-256 取得官方安裝程式或專屬套件。`installer_runtime.py` 會記錄模式與安裝來源，再下載 Gemma 模型、驗證模型回應並準備 BabelDOC 的字型和版面資源。模型回傳的授權文字會存入本工具的資料目錄。
