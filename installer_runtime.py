"""Prepare the selected Ollama connection, model, and PDF resources."""
import argparse
import configparser
import json
import os
import subprocess
import sys
import threading
import time

import httpx
import psutil

from app_paths import DATA_ROOT, INSTALLED, LOGS, OLLAMA_URL, ROOT, PRIVATE_OLLAMA, ollama_details
from launcher import ensure_ollama, stop
from windows_job import protect_launcher_process_tree

MODEL = "gemma4:e2b-it-qat"


def progress(percent, message):
    print(f"BABELDOC_PROGRESS={percent}|{message}", flush=True)


def watch_installer(pid):
    try:
        psutil.Process(pid).wait()
    except psutil.NoSuchProcess:
        pass
    # Closing this process also closes its Job Object and its Ollama children.
    os._exit(1)


def prepare_model():
    last_progress = None
    with httpx.Client(base_url=OLLAMA_URL, trust_env=False, timeout=120) as client:
        with client.stream("POST", "/api/pull", json={"model": MODEL, "stream": True}) as response:
            response.raise_for_status()
            success = False
            for line in response.iter_lines():
                if not line:
                    continue
                event = json.loads(line)
                if event.get("error"):
                    raise RuntimeError(event["error"])
                status = event.get("status", "Downloading model")
                total = event.get("total", 0)
                percent = int(100 * event.get("completed", 0) / total) if total else 0
                current = (status, percent)
                if current != last_progress:
                    progress(20 + min(65, percent * 65 // 100), f"{MODEL}: {status} {percent}%")
                    last_progress = current
                success = status == "success"
            if not success:
                raise RuntimeError("Model download ended before Ollama confirmed success. Run repair to resume.")
        response = client.post("/api/show", json={"model": MODEL})
        response.raise_for_status()
        license_text = response.json().get("license")
        if license_text:
            license_folder = DATA_ROOT / ("models" if PRIVATE_OLLAMA else "licenses")
            license_folder.mkdir(parents=True, exist_ok=True)
            (license_folder / "Gemma-LICENSE.txt").write_text(license_text, encoding="utf-8")
        # Test the downloaded weights through the same local API used for translation.
        progress(87, "Checking the downloaded model / 驗證模型")
        response = client.post("/api/chat", timeout=600, json={
            "model": MODEL, "stream": False, "think": False,
            "messages": [{"role": "user", "content": "Translate into Traditional Chinese. Output translation only: Hello."}],
            "options": {"num_predict": 128, "temperature": 0},
        })
        response.raise_for_status()
        if not response.json().get("message", {}).get("content", "").strip():
            raise RuntimeError("The downloaded model returned an empty response.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent-pid", type=int)
    parser.add_argument("--configure", choices=("shared", "private"))
    parser.add_argument("--executable", default="")
    parser.add_argument("--owned", choices=("0", "1"), default="0")
    args = parser.parse_args()
    if not INSTALLED:
        raise RuntimeError("This command is for the Windows installed edition.")
    if args.configure:
        config = configparser.ConfigParser(interpolation=None)
        config["Ollama"] = {"Mode": args.configure, "Executable": args.executable,
                            "InstalledByBabelDOC": args.owned}
        with (ROOT / "ollama.ini").open("w", encoding="utf-16") as file:
            config.write(file)
        return
    LOGS.mkdir(parents=True, exist_ok=True)
    ready = DATA_ROOT / "installation-ready.json"
    ready.unlink(missing_ok=True)
    protect_launcher_process_tree()
    if args.parent_pid:
        threading.Thread(target=watch_installer, args=(args.parent_pid,), daemon=True).start()
    progress(0, "Checking PDF components / 檢查 PDF 元件")
    subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "worker.py"), "--check-runtime"],
                   cwd=ROOT, check=True, timeout=120)
    import app
    assert app.app.test_client().get("/api/health").status_code == 200
    details = ollama_details()
    print(f"Ollama connection: {json.dumps(details, ensure_ascii=False)}", flush=True)
    progress(10, "Connecting to Ollama / 連接 Ollama")
    stop()
    ensure_ollama()
    progress(20, "Downloading model / 下載翻譯模型")
    prepare_model()
    progress(90, "Downloading fonts and layout resources / 下載字型與版面模型")
    subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "worker.py"), "--prepare-assets"],
                   cwd=ROOT, check=True, timeout=3600)
    ready.write_text(json.dumps({"model": MODEL, "completed": time.time(), "ollama": details}), encoding="utf-8")
    progress(100, "Ready / 安裝完成")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        LOGS.mkdir(parents=True, exist_ok=True)
        (LOGS / "install-error.log").write_text(str(exc), encoding="utf-8")
        print(f"Installation preparation failed: {exc}", flush=True)
        sys.exit(1)
