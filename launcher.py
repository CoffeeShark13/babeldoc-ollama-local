"""Start and stop this project's local server without changing system settings."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser

import psutil
from model_profile import SOURCE_MODEL, TRANSLATION_MODEL

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "logs"
STATE = ROOT / "runtime" / "server.json"
URL = "http://127.0.0.1:7860"
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def get_json(url):
    with NO_PROXY.open(url, timeout=2) as response:
        return json.load(response)


def gui_ready():
    try:
        return get_json(URL + "/api/health").get("app") == "babeldoc-local"
    except Exception:
        return False


def notify(message):
    print(message)
    if sys.executable.lower().endswith("pythonw.exe"):
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, "BabelDOC Local", 0x10)


def verify_ollama_loopback():
    for item in psutil.net_connections(kind="tcp"):
        if item.status == "LISTEN" and item.laddr.port == 11434:
            if item.laddr.ip not in {"127.0.0.1", "::1"}:
                raise RuntimeError("Ollama is listening on external interfaces. Set OLLAMA_HOST=127.0.0.1:11434 and restart Ollama first.")


def ensure_ollama():
    verify_ollama_loopback()
    try:
        get_json("http://127.0.0.1:11434/api/tags")
        return
    except Exception:
        pass
    executable = shutil.which("ollama") or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe")
    env = os.environ.copy()
    env.update(OLLAMA_HOST="127.0.0.1:11434", OLLAMA_NO_CLOUD="1")
    with (LOGS / "ollama-launcher.log").open("a", encoding="utf-8") as output:
        subprocess.Popen([executable, "serve"], env=env, stdout=output, stderr=output,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for _ in range(60):
        try:
            get_json("http://127.0.0.1:11434/api/tags")
            verify_ollama_loopback()
            return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("Ollama did not start. Check logs/ollama-launcher.log.")


def ensure_translation_profile():
    names = {model["name"] for model in get_json("http://127.0.0.1:11434/api/tags").get("models", [])}
    if SOURCE_MODEL not in names or TRANSLATION_MODEL in names:
        return
    executable = shutil.which("ollama") or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe")
    env = os.environ.copy()
    env.update(OLLAMA_HOST="127.0.0.1:11434", OLLAMA_NO_CLOUD="1")
    with (LOGS / "model-profile.log").open("a", encoding="utf-8") as output:
        subprocess.run([executable, "create", TRANSLATION_MODEL, "-f", str(ROOT / "modelfiles/gemma4-pdf64k.Modelfile")],
                       env=env, stdout=output, stderr=output, check=True, timeout=120,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def start(open_browser=True):
    LOGS.mkdir(exist_ok=True)
    STATE.parent.mkdir(exist_ok=True)
    ensure_ollama()
    ensure_translation_profile()
    if not gui_ready():
        python = ROOT / ".venv" / "Scripts" / "python.exe"
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        with (LOGS / "gui.log").open("a", encoding="utf-8") as output:
            process = subprocess.Popen([str(python), str(ROOT / "app.py")], cwd=ROOT,
                                       env=env, stdout=output, stderr=output,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        state = {"pid": process.pid, "created": psutil.Process(process.pid).create_time(), "root": str(ROOT)}
        STATE.write_text(json.dumps(state), encoding="utf-8")
        for _ in range(80):
            if gui_ready():
                break
            if process.poll() is not None:
                raise RuntimeError("The GUI could not start. Check logs/gui.log (port 7860 may be occupied).")
            time.sleep(0.25)
        else:
            process.terminate()
            raise RuntimeError("The GUI did not respond. Check logs/gui.log.")
    if open_browser:
        webbrowser.open(URL)
    print(URL)


def stop():
    if not STATE.exists():
        print("No GUI process recorded. Ollama was not stopped.")
        return
    state = json.loads(STATE.read_text(encoding="utf-8"))
    try:
        process = psutil.Process(state["pid"])
        command = process.cmdline()
        if (abs(process.create_time() - state["created"]) > 0.1
                or str(ROOT / "app.py") not in command or state["root"] != str(ROOT)):
            raise RuntimeError("Process identity changed; refusing to stop an unrelated process.")
        # Only this GUI and its worker descendants. Never stop an existing Ollama instance.
        children = process.children(recursive=True)
        for child in reversed(children):
            try:
                child.terminate()
            except psutil.NoSuchProcess:
                pass
        process.terminate()
        psutil.wait_procs([process, *children], timeout=5)
    except psutil.NoSuchProcess:
        pass
    STATE.unlink(missing_ok=True)
    print("GUI stopped. Ollama was not stopped.")


if __name__ == "__main__":
    try:
        if "--stop" in sys.argv:
            stop()
        else:
            start(open_browser="--no-browser" not in sys.argv)
    except Exception as error:
        LOGS.mkdir(exist_ok=True)
        (LOGS / "launcher-error.log").write_text(str(error), encoding="utf-8")
        notify(str(error))
        sys.exit(1)
