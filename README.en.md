![Paper Translator — local PDF translation](docs/github-banner.png)

# BabelDOC Local for Windows

[繁體中文](README.md) · **English**

**[Download the Windows x64 installer](https://github.com/CoffeeShark13/babeldoc-ollama-local/releases/latest/download/BabelDOC-Local-install-x64.exe)** · [Release notes and source code](https://github.com/CoffeeShark13/babeldoc-ollama-local/releases/latest)

Translate research papers on your own PC and compare the result with the original PDF. Select one or more papers, choose the languages and a local model, then preview or download both a translated PDF and a bilingual PDF for each paper.

[CoffeeShark13](https://github.com/CoffeeShark13) created this independent Windows integration. [BabelDOC 0.8.1](https://github.com/funstory-ai/BabelDOC) extracts text and reconstructs the PDF layout. [Ollama](https://ollama.com/) runs a language model such as [Google DeepMind's Gemma 4](https://deepmind.google/models/gemma/) locally. This project supplies the desktop launcher, browser interface, translation controls and Windows installer.

**Already using v1.0.0?** Download the new installer once and run it over your existing installation. Keep the same folder and Ollama mode. Your documents and translation history stay in place. Version 1.1.0 adds [update checks](#updates), a [queue for multiple PDFs](#translate-and-queue-papers), light and dark themes, and [optional proofreading](#translation-and-proofreading).

## Install on Windows

The easiest way to start is the [Windows x64 installer](https://github.com/CoffeeShark13/babeldoc-ollama-local/releases/latest/download/BabelDOC-Local-install-x64.exe). Allow **at least 12 GB of free space** and an internet connection for initial setup. The installer bundles Python and the PDF packages. Large models and long documents can require additional disk space and memory.

1. Run `BabelDOC-Local-install-x64.exe`. The wizard supports English and Traditional Chinese, and follows the Windows light or dark theme.
2. Choose how to run Ollama. **Share the host's Ollama** is the default. The wizard searches PATH, the Windows installation registry and the standard installation folder, then displays the location it found. It reuses an existing installation. If needed, it downloads the official Ollama installer and lets you choose a folder. The default is `%LOCALAPPDATA%\Programs\Ollama`.
3. Let setup prepare `gemma4:e2b-it-qat`, fonts and PDF layout resources. It verifies the SHA-256 of any Ollama package it downloads and tests that the model returns text. The Microsoft Visual C++ x64 runtime installer may request administrator approval or a restart.
4. Launch **BabelDOC Local** from the desktop or Start menu. The app opens [the local workspace](http://127.0.0.1:7860) in your browser. The web interface uses Traditional Chinese. Key button labels are included below. Use the tray icon to reopen the workspace after closing a tab.

If a download stops partway through, open **Repair BabelDOC Local** from the Start menu or rerun the installer. The app installer is unsigned. Windows Smart App Control may block it or a native component. See [Troubleshooting](#troubleshooting).

### Choose an Ollama installation

| Mode | Local endpoint | Default model directory |
| --- | --- | --- |
| Shared, including installations from source | `http://127.0.0.1:11434/v1` | `%USERPROFILE%\.ollama\models` |
| Private, available in the Windows wizard | `http://127.0.0.1:11435/v1` | `%LOCALAPPDATA%\BabelDOC Local\models` |

In shared mode, other apps and the standard Ollama command line use the same model library. Open a new PowerShell session and run `ollama pull gemma4:e2b-it-qat` or substitute another local model name. Refresh the model list in the workspace after the download finishes. Private mode keeps an independent runtime and model library for BabelDOC Local.

Select the Ollama connection indicator at the top of the workspace to see the mode, endpoint, executable and estimated model directory. For a shared installation, `(Get-Command ollama).Source` shows the executable visible to PowerShell. The Ollama service's `OLLAMA_MODELS` setting determines its actual model directory. The value of `$env:OLLAMA_MODELS` in your terminal may differ if the service started in another environment.

## Translate and queue papers

1. Drag one or more PDFs into the workspace or choose files. The upload limit is **100 MB per PDF**. Remove password protection first. For a first test, try a document with a selectable text layer.
2. Choose the source and target languages. English to Traditional Chinese (Taiwan) is the default. Simplified Chinese, Japanese, Korean, German, French and Spanish are also available. The language choices apply to both the model test and the translation prompt.
3. Choose a downloaded model and use **Test model** (測試模型) to check its response. Start with `gemma4:e2b-it-qat` if you're unsure which to use.
4. Pick **Side by side** (左右並排) for matching original and translated pages on one wide page, or **Alternating pages** (交替頁面) for an original page followed by its translation. Both layouts compare whole pages.
5. Leave the page range blank for the whole document. To try a few pages, enter `1-3` or `1,3,5-8`. The output contains only those pages. A range submitted with multiple PDFs must be valid for each file you want to translate.
6. Choose **Start translation** (開始翻譯). Each PDF gets its own job with a copy of the selected settings. You can add more papers while the first one runs.

The **Translation queue** (翻譯佇列) runs one PDF at a time in submission order to limit GPU memory contention. A failed job does not block the next paper. Removing a waiting job leaves the active model alone. **Stop translation** (停止翻譯) ends the active worker and asks Ollama to unload its model. The workspace reports whether unloading succeeded. The next job can load a model again immediately.

**Recent translations** (最近翻譯) shows five finished jobs per page and keeps your place as progress updates. Select a record to open **Job details** (工作詳情) and inspect its settings, status and log without replacing the running job. For a completed job, switch between the translated and bilingual PDFs, page through the preview, zoom in or download either file.

Closing the browser tab leaves the queue running. Exiting the desktop application or shutting down Windows interrupts the current translation. On the next launch, waiting jobs resume in order. Submit a stopped or interrupted paper again to translate it from the beginning.

## Translation and proofreading

BabelDOC groups text into paragraphs and separates layout information from the text sent to Ollama. The app limits the size of each request and splits oversized batches or paragraphs. It carries short context hints where available. Splitting a paper into requests can still lead to inconsistent terminology across sections.

| Control | What it changes |
| --- | --- |
| **Proofread translation** (譯文校對) | Optional and off by default. The same local model compares the source and draft in a separate request with reasoning disabled. This takes longer. If the revised text fails validation, the app keeps the validated draft. |
| **Draft reasoning** (初譯推理模式) | Off by default. You can use the model's default reasoning for the first pass. Reasoning can consume the generation budget before the model returns translated text. |
| **Output limit per reply** (每次回覆的輸出上限) | Choose 2,048, 4,096, 8,192, 10,000, 16,384 or 50,000 tokens. The default is 50,000. A reply can finish earlier, and the app reduces the effective limit to fit the available context. |

The context window must accommodate instructions, source text and generated tokens. For translation, the app requests up to 8,192 tokens of context for ordinary profiles or 65,536 for the dedicated Gemma profile, subject to the model's advertised limit. It estimates input size conservatively using UTF-8 bytes. The source text budget is capped at 3,072 bytes per batch and shrinks for smaller output limits or context windows. This estimate is separate from Ollama's actual token count.

Proofreading gets a fresh request with the relevant source and draft. The app checks for missing or empty translations, mismatched paragraph identifiers, damaged placeholders and responses cut off by the output limit. It can retry with reasoning disabled or smaller pieces. If a revision changes the numbers in a draft, the app keeps the draft for that segment. These checks cannot guarantee that a translation preserves every number, reference, table, figure or technical term.

If `gemma4:12b` is already available, the launcher can create a separate `gemma4:12b-pdf64k` profile using the existing weights. Its [Modelfile](modelfiles/gemma4-pdf64k.Modelfile) sets a context window of 65,536 tokens and a generation ceiling of 50,000. The original profile stays intact. A larger context window can increase memory use.

In one [local comparison](VALIDATION.md) on a single Gemma 4 12B paragraph, the model produced a translation in 277 generated tokens with reasoning disabled. With its default reasoning, it used the 50,000-token budget and returned no final translation. Results vary by model and input.

Translation caching is enabled and automatic glossary extraction is disabled. After PDF generation, the app also checks BabelDOC's tracking records for long passages with empty translations. Review any warnings and compare important sections against the original. Scanned pages may need OCR first. The app relies on BabelDOC and ONNX Runtime for layout analysis, and complex layouts can shift.

## Updates

**Windows installation.** Open **Software updates** (軟體更新) in the toolbar or select the version number in the footer. Use **Check for updates** (檢查更新) to query this repository's latest stable GitHub release. The installed edition checks automatically when you first open the workspace each day. Turn off **Automatically check for new versions** (自動檢查新版本) to check manually. The preference is stored in the current browser.

When a newer version is available, finish or cancel the active job and clear any waiting jobs before updating. Choose **Download and open the installer** (下載並開啟安裝精靈) to approve the download. The app verifies the file size and SHA-256 published by GitHub before opening the wizard. Complete the wizard and reopen BabelDOC Local. The wizard uses the existing installation folder and Ollama mode. It can reuse an already prepared runtime and model library.

If the check fails or you're upgrading from v1.0.0, use the [latest installer](https://github.com/CoffeeShark13/babeldoc-ollama-local/releases/latest/download/BabelDOC-Local-install-x64.exe) manually. The installer closes the running app, so let any translation you want to keep finish first. You can update in place without uninstalling.

**Source installation.** The workspace defaults to manual release checks and leaves your source files alone. Stop the server first. For a Git checkout on the main branch, run the following in the project folder to update to the latest branch contents, which may include changes newer than a release.

```powershell
git pull --ff-only
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
```

For an exact release, download its **Source code (zip)** from [GitHub Releases](https://github.com/CoffeeShark13/babeldoc-ollama-local/releases). If you used a ZIP previously, keep your existing `runtime` folder when replacing the source files, then rerun `setup.ps1`.

## Install from source

1. Clone this repository or use **Code → Download ZIP**. After checking the source, choose **Properties → Unblock** on the ZIP if Windows offers that option, then extract it. Open the folder containing `setup.ps1`.
2. Install [64-bit Python 3.12](https://www.python.org/downloads/windows/) with **Add python.exe to PATH** selected. Install [Ollama for Windows](https://ollama.com/download/windows) or use the official PowerShell installation script.

   ```powershell
   Invoke-RestMethod https://ollama.com/install.ps1 | Invoke-Expression
   ```

3. Open a new PowerShell window in the project folder and run the following commands.

   ```powershell
   python --version
   powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1
   ollama pull gemma4:e2b-it-qat
   ```

4. Double-click `start.cmd` and keep its command window open. Try translating page `1` to confirm the model and PDF tools work together. Missing fonts and layout resources may download during the first translation.

The setup script creates `.venv` inside the project and checks that the worker and GUI load. See [requirements.txt](requirements.txt) for direct dependencies and [requirements.lock.txt](requirements.lock.txt) for locked versions. The Windows source setup has been tested with Python 3.12. The installer includes its own embedded Python.

## Local connections and stored data

The browser interface listens on `127.0.0.1:7860`. The launcher checks that Ollama listens on a loopback address and, in private mode, verifies the executable location. The app does not create a public link or require an inbound firewall rule. It checks the host, client address and origin, uses a random token for protected API requests and does not enable cross-origin access.

The model picker excludes cloud aliases. The app checks the selected model again when each queued job starts. When the launcher starts Ollama, it sets `OLLAMA_NO_CLOUD=1` for that process. An Ollama service that was already running retains its own configuration.

Documents and translation requests stay on the PC. Installation, missing resources, model downloads and GitHub release checks use the network. The web interface uses local assets without a CDN, external fonts or third-party analytics. Other processes on the same PC may still have access to local files and services. PDF parsing runs without an operating-system sandbox.

For an installed copy, the data folder is `%LOCALAPPDATA%\BabelDOC Local`. For a source installation, it is the project folder.

| Relative path | Contents |
| --- | --- |
| `runtime/jobs/<job-id>/` | Original PDF, job settings, logs, working files and output PDFs. These are retained until removed. |
| `runtime/home/.cache/babeldoc/` | Layout models, fonts, character data and translation cache |
| `logs/` | Startup, installation and diagnostic logs |
| `models/` | Private Ollama models, when that mode is selected |

## Stop or uninstall

**Stop the application.** Right-click the tray icon and choose **Exit** (結束程式). For the source edition, close the `start.cmd` window or press Ctrl+C. Both editions also provide `stop.cmd`. Stopping the launcher closes the web server, its translation worker and any Ollama process the launcher started. A pre-existing Ollama service keeps running.

**Uninstall the desktop edition.** Open **Windows Settings → Apps → Installed apps → BabelDOC Local**, choose **Uninstall BabelDOC Local** in the Start menu or run `unins000.exe` in the installation folder. The uninstaller stops the app and removes its embedded Python, packages, private Ollama runtime and shortcuts.

- Download any PDFs you want to keep before agreeing to delete app data. **Yes** permanently deletes the app's data folder, including documents, history, caches, logs and private models. **No** keeps the data for a later installation.
- If the wizard originally installed shared Ollama for you, a separate prompt asks whether to remove it. **No** is the default. **Yes** opens Ollama's own uninstaller, where you can decide whether to delete its models. A shared Ollama installation you already had is left in place.
- For unattended removal, `/VERYSILENT /PURGEDATA=1` explicitly requests deletion of the app's data. Add `/REMOVEOLLAMA=1` to remove a shared Ollama installation that this app installed. Silent removal keeps shared models.

**Remove a source installation.** Save wanted PDFs, stop the app, then delete the project folder. This also removes the local `.venv`, `logs` and `runtime` folders. System Python, separately installed Ollama and its shared models live elsewhere.

## Troubleshooting

| Symptom | What to try |
| --- | --- |
| Ollama is unreachable or a model is missing | Start Ollama, check the connection indicator and choose **Reconnect** (重新連線). In shared mode, run `ollama pull gemma4:e2b-it-qat` in PowerShell if needed. In private mode, use **Repair BabelDOC Local**. |
| The app exits on startup | Read the last lines of `logs/gui.log` in the [data folder](#local-connections-and-stored-data). For an installation failure, check `logs/install-error.log`. If the error names port 7860, use the command below to find its process ID. |
| PyMuPDF cannot load `_extra` because a module is missing | A missing `MSVCP140.dll` can cause this. Install or repair the [Microsoft Visual C++ v14 Redistributable for x64](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/), follow any restart prompt, then retry. See [PyMuPDF installation troubleshooting](https://pymupdf.readthedocs.io/en/latest/installation.html#problems-after-installation). |
| Windows App Control blocked `_mupdf` or another native component | On a managed PC, ask IT to check [Code Integrity event 3077](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations) and review approved installation options. Personal PCs with Smart App Control may also block unsigned components. Changing models or unblocking the ZIP cannot resolve this policy block. |
| Windows blocked the `chardet` module `magic` | Rerun the current `setup.ps1` for a source installation. It installs the upstream [pure-Python chardet 7.7.0 wheel](https://pypi.org/project/chardet/7.7.0/#files) and checks the translation worker. |
| A translation failed or the wrong result is open | Select the correct paper under **Recent translations**, then open its execution log (執行記錄) or read `runtime/jobs/<job-id>/translation.log`. Test the model and try a single page. |
| The preview is blank | The workspace renders each output page locally as an image. Download the PDF and open it in a local reader if a page fails to load. |

To find the process listening on the web interface's port, run the following in PowerShell.

```powershell
Get-NetTCPConnection -LocalPort 7860 -State Listen | Select-Object LocalAddress, OwningProcess
```

For a source installation, run these checks in the project folder.

```powershell
Get-Content -LiteralPath .\logs\gui.log -Tail 30
.\.venv\Scripts\python.exe -c "import pymupdf; print(pymupdf.VersionBind)"
.\.venv\Scripts\python.exe worker.py --check-runtime
```

The worker uses ONNX Runtime 1.23.2. It preloads the Microsoft runtime from Windows System32 to avoid conflicts with older DLLs bundled in some Anaconda environments. The worker adapts BabelDOC's command line and progress events. Test this integration again before changing BabelDOC versions.

## License and credits

This integration is released under the [GNU AGPL 3.0](LICENSE). See [Credits and third-party components](CREDITS.md) for authorship, development assistance and upstream licenses. The [source and build notes](packaging/THIRD_PARTY_SOURCES.md) describe how to build the Windows installer and obtain corresponding sources.

- [BabelDOC source and license](https://github.com/funstory-ai/BabelDOC)
- [Ollama source and license](https://github.com/ollama/ollama)
- [Gemma 4 E2B IT QAT](https://ollama.com/library/gemma4:e2b-it-qat) and [Gemma 4 12B](https://ollama.com/library/gemma4:12b)
