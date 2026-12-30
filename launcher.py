"""Start and stop this project's local server without changing system settings."""
import json
import msvcrt
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

import psutil
from app_paths import PRIVATE_OLLAMA, OLLAMA_EXECUTABLE, LOGS, ROOT, RUNTIME, OLLAMA_URL, OLLAMA_PORT, ollama_environment
from model_profile import SOURCE_MODEL, TRANSLATION_MODEL
from windows_job import protect_launcher_process_tree

STATE = RUNTIME / "server.json"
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


def open_browser():
    try:
        subprocess.run(
            [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", "start", "", URL],
            cwd=os.environ.get("SystemRoot", r"C:\Windows"),
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB | subprocess.CREATE_NO_WINDOW,
            check=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        print(f"Open {URL} in your browser.", flush=True)


def verify_ollama_loopback():
    for item in psutil.net_connections(kind="tcp"):
        if item.status == "LISTEN" and item.laddr.port == OLLAMA_PORT:
            if item.laddr.ip not in {"127.0.0.1", "::1"}:
                raise RuntimeError(f"Ollama is listening on external interfaces. Set OLLAMA_HOST=127.0.0.1:{OLLAMA_PORT} and restart Ollama first.")
            if PRIVATE_OLLAMA:
                if not item.pid or Path(psutil.Process(item.pid).exe()).resolve() != (ROOT / "ollama" / "ollama.exe").resolve():
                    raise RuntimeError(f"Port {OLLAMA_PORT} is occupied by another application. Close it before starting BabelDOC Local.")


def ensure_ollama():
    verify_ollama_loopback()
    try:
        get_json(OLLAMA_URL + "/api/tags")
        return
    except Exception:
        pass
    executable = ollama_executable()
    if not Path(executable).is_file():
        raise RuntimeError("Ollama is not installed. Install Ollama for Windows, then try again.")
    env = ollama_environment()
    with (LOGS / "ollama-launcher.log").open("a", encoding="utf-8") as output:
        subprocess.Popen([executable, "serve"], env=env, stdout=output, stderr=output,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for _ in range(60):
        try:
            get_json(OLLAMA_URL + "/api/tags")
            verify_ollama_loopback()
            return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("Ollama did not start. Check logs/ollama-launcher.log.")


def ollama_executable():
    if PRIVATE_OLLAMA:
        return ROOT / "ollama" / "ollama.exe"
    if OLLAMA_EXECUTABLE:
        return Path(OLLAMA_EXECUTABLE)
    return shutil.which("ollama") or Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"


def ensure_translation_profile():
    names = {model["name"] for model in get_json(OLLAMA_URL + "/api/tags").get("models", [])}
    if SOURCE_MODEL not in names or TRANSLATION_MODEL in names:
        return
    executable = ollama_executable()
    env = ollama_environment()
    with (LOGS / "model-profile.log").open("a", encoding="utf-8") as output:
        subprocess.run([executable, "create", TRANSLATION_MODEL, "-f", str(ROOT / "modelfiles/gemma4-pdf64k.Modelfile")],
                       env=env, stdout=output, stderr=output, check=True, timeout=120,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def gui_exit_message(log_path, log_start, exit_code):
    heading = f"BabelDOC Local could not start or exited unexpectedly (exit code {exit_code})."
    with log_path.open("rb") as log:
        end = log.seek(0, os.SEEK_END)
        log.seek(max(min(log_start, end), end - 8192))
        recent = log.read().decode("utf-8", errors="replace").strip().splitlines()[-12:]
    if recent:
        return "\n".join([heading, *recent, f"Full log: {log_path}"])
    return f"{heading}\nNo Python output was logged. Re-run setup.ps1 and check Windows Security if the process was blocked."


def start(show_browser=True):
    if gui_ready():
        verify_ollama_loopback()
        if show_browser:
            open_browser()
        print(f"BabelDOC Local is already running at {URL}. Use its original window to stop it.", flush=True)
        return
    LOGS.mkdir(parents=True, exist_ok=True)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with STATE.with_suffix(".lock").open("a+b") as lock:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise RuntimeError("BabelDOC Local is already starting. Use the original window.") from exc
        protect_launcher_process_tree()
        owner = psutil.Process()
        state = {"pid": owner.pid, "created": owner.create_time(), "root": str(ROOT), "managed": True}
        pending = STATE.with_suffix(".tmp")
        pending.write_text(json.dumps(state), encoding="utf-8")
        pending.replace(STATE)
        print("Keep this window open. Close it or press Ctrl+C to stop BabelDOC Local.", flush=True)
        ensure_ollama()
        ensure_translation_profile()
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        log_path = LOGS / "gui.log"
        with log_path.open("ab") as output:
            log_start = output.tell()
            process = subprocess.Popen([sys.executable, "-B", "-X", "utf8", str(ROOT / "app.py")], cwd=ROOT,
                                       env=env, stdout=output, stderr=output,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(80):
            if gui_ready():
                break
            exit_code = process.poll()
            if exit_code is not None:
                raise RuntimeError(gui_exit_message(log_path, log_start, exit_code))
            time.sleep(0.25)
        else:
            raise RuntimeError("The GUI did not respond. Check logs/gui.log.")
        if show_browser:
            open_browser()
        print(URL, flush=True)
        exit_code = process.wait()
        if exit_code:
            raise RuntimeError(gui_exit_message(log_path, log_start, exit_code))


def stop():
    if not STATE.exists():
        print("No GUI process recorded. Ollama was not stopped.")
        return
    state = json.loads(STATE.read_text(encoding="utf-8"))
    try:
        process = psutil.Process(state["pid"])
        command = process.cmdline()
        entry = "launcher.py" if state.get("managed") else "app.py"
        cwd = Path(process.cwd())
        if (abs(process.create_time() - state["created"]) > 0.1
                or not any(Path(arg).name == entry and (cwd / arg).resolve() == ROOT / entry for arg in command[1:])
                or state["root"] != str(ROOT)):
            raise RuntimeError("Process identity changed; refusing to stop an unrelated process.")
        children = process.children(recursive=True)
        current = psutil.Process()
        if state.get("managed") and current in children:
            # During an in-app upgrade, the detached installer and its --stop
            # command (including conhost) still descend from the GUI. Exclude
            # that branch without skipping the GUI or any translation workers.
            for parent in current.parents():
                if parent == process:
                    break
                if (parent.name().startswith("BabelDOC-update-")
                        and Path(parent.cmdline()[0]).parent == RUNTIME / "updates"):
                    detached = {parent, *parent.children(recursive=True)}
                    children = [child for child in children if child not in detached]
                    break
        # Older releases recorded the GUI PID without a Windows Job Object.
        if not state.get("managed"):
            for child in reversed(children):
                try:
                    child.terminate()
                except psutil.NoSuchProcess:
                    pass
        (RUNTIME / "stop-requested").write_text("stop", encoding="ascii")
        process.terminate()
        _, alive = psutil.wait_procs([process, *children], timeout=10)
        if alive:
            raise RuntimeError("Some BabelDOC processes are still exiting. Try again before deleting files.")
    except psutil.NoSuchProcess:
        pass
    print("BabelDOC Local stopped. Any Ollama instance running before launch was left alone.")


def watch_desktop_parent(pid):
    try:
        psutil.Process(pid).wait()
    except psutil.NoSuchProcess:
        pass
    # Exiting releases the Job Object and every process owned by this launcher.
    os._exit(0)


if __name__ == "__main__":
    try:
        if "--parent-pid" in sys.argv:
            parent_pid = int(sys.argv[sys.argv.index("--parent-pid") + 1])
            threading.Thread(target=watch_desktop_parent, args=(parent_pid,), daemon=True).start()
        if "--stop" in sys.argv:
            stop()
        else:
            start(show_browser="--no-browser" not in sys.argv)
    except KeyboardInterrupt:
        pass
    except Exception as error:
        LOGS.mkdir(parents=True, exist_ok=True)
        (LOGS / "launcher-error.log").write_text(str(error), encoding="utf-8")
        print(str(error), file=sys.stderr)
        sys.exit(1)
