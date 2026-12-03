import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INSTALLED = (ROOT / "installed.mode").is_file()
DATA_ROOT = ROOT
if INSTALLED:
    local_app_data = os.environ.get("LOCALAPPDATA")
    DATA_ROOT = (Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local") / "BabelDOC Local"

RUNTIME = DATA_ROOT / "runtime"
LOGS = DATA_ROOT / "logs"
OLLAMA_PORT = 11435 if INSTALLED else 11434
OLLAMA_URL = f"http://127.0.0.1:{OLLAMA_PORT}"


def ollama_environment():
    env = os.environ.copy()
    env.update(OLLAMA_HOST=f"127.0.0.1:{OLLAMA_PORT}", OLLAMA_NO_CLOUD="1")
    if INSTALLED:
        env["OLLAMA_MODELS"] = str(DATA_ROOT / "models")
    return env
