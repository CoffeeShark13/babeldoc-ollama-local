import configparser
import os
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INSTALLED = (ROOT / "installed.mode").is_file()
DATA_ROOT = ROOT
if INSTALLED:
    local_app_data = os.environ.get("LOCALAPPDATA")
    DATA_ROOT = (Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local") / "BabelDOC Local"

RUNTIME = DATA_ROOT / "runtime"
LOGS = DATA_ROOT / "logs"
_ollama_settings = configparser.ConfigParser(interpolation=None)
if INSTALLED:
    _config_file = ROOT / "ollama.ini"
    if _config_file.is_file():
        _encoding = "utf-16" if _config_file.read_bytes().startswith(b"\xff\xfe") else "utf-8-sig"
        _ollama_settings.read(_config_file, encoding=_encoding)
OLLAMA_MODE = _ollama_settings.get("Ollama", "Mode", fallback="private" if INSTALLED else "shared")
if OLLAMA_MODE not in {"shared", "private"}:
    raise ValueError("Unsupported Ollama mode in ollama.ini")
PRIVATE_OLLAMA = OLLAMA_MODE == "private"
OLLAMA_EXECUTABLE = _ollama_settings.get("Ollama", "Executable", fallback="")
OLLAMA_PORT = 11435 if PRIVATE_OLLAMA else 11434
OLLAMA_URL = f"http://127.0.0.1:{OLLAMA_PORT}"


def ollama_environment():
    env = os.environ.copy()
    env.update(OLLAMA_HOST=f"127.0.0.1:{OLLAMA_PORT}", OLLAMA_NO_CLOUD="1")
    if PRIVATE_OLLAMA:
        env["OLLAMA_MODELS"] = str(DATA_ROOT / "models")
    return env


def ollama_details():
    model_path = DATA_ROOT / "models" if PRIVATE_OLLAMA else Path(os.environ.get("OLLAMA_MODELS") or Path.home() / ".ollama" / "models")
    executable = ROOT / "ollama/ollama.exe" if PRIVATE_OLLAMA else (OLLAMA_EXECUTABLE or shutil.which("ollama") or "")
    return {"mode": OLLAMA_MODE, "endpoint": OLLAMA_URL,
            "executable": str(executable), "models": str(model_path)}
