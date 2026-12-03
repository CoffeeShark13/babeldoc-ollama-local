import json
import os
import configparser
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import httpx

import installer_runtime


ROOT = Path(__file__).resolve().parents[1]


class InstallerRuntimeTests(unittest.TestCase):
    def test_configuration_command_preserves_unicode_paths_and_install_ownership(self):
        for mode in ("shared", "private"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(dir=ROOT / "runtime") as directory:
                folder = Path(directory)
                for name in ("app_paths.py", "installer_runtime.py", "launcher.py", "windows_job.py", "model_profile.py"):
                    shutil.copyfile(ROOT / name, folder / name)
                (folder / "installed.mode").touch()
                executable = str(folder / "共用 Ollama/ollama.exe") if mode == "shared" else ""
                subprocess.run([
                    sys.executable, "-B", "-X", "utf8", str(folder / "installer_runtime.py"),
                    "--configure", mode, "--executable", executable, "--owned", "1",
                ], cwd=folder, check=True, capture_output=True, timeout=15)
                settings = configparser.ConfigParser(interpolation=None)
                settings.read(folder / "ollama.ini", encoding="utf-16")
                self.assertEqual(settings["Ollama"]["mode"], mode)
                self.assertEqual(settings["Ollama"]["executable"], executable)
                self.assertEqual(settings["Ollama"]["installedbybabeldoc"], "1")
                if sys.platform == "win32":
                    import ctypes
                    result = ctypes.create_unicode_buffer(32768)
                    ctypes.windll.kernel32.GetPrivateProfileStringW(
                        "Ollama", "Executable", "missing", result, len(result), str(folder / "ollama.ini"),
                    )
                    self.assertEqual(result.value, executable)

    def test_shared_installation_reuses_host_model_environment(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "runtime") as directory:
            folder = Path(directory)
            (folder / "installed.mode").touch()
            executable = folder / "主機 Ollama/ollama.exe"
            (folder / "ollama.ini").write_text(
                f"[Ollama]\nMode=shared\nExecutable={executable}\nInstalledByBabelDOC=0\n", encoding="utf-16",
            )
            models = str(folder / "共用模型")
            with patch.dict(os.environ, {"LOCALAPPDATA": str(folder / "data"), "OLLAMA_MODELS": models}):
                namespace = {"__file__": str(folder / "app_paths.py")}
                exec((ROOT / "app_paths.py").read_text(encoding="utf-8"), namespace)
                environment = namespace["ollama_environment"]()
                details = namespace["ollama_details"]()
            self.assertEqual(namespace["OLLAMA_URL"], "http://127.0.0.1:11434")
            self.assertEqual(environment["OLLAMA_MODELS"], models)
            self.assertEqual(details["executable"], str(executable))
            self.assertEqual(details["models"], models)

    def test_installed_paths_use_private_port_and_model_directory(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "runtime") as directory:
            folder = Path(directory)
            (folder / "installed.mode").touch()
            with patch.dict(os.environ, {"LOCALAPPDATA": str(folder / "data")}):
                namespace = {"__file__": str(folder / "app_paths.py")}
                exec((ROOT / "app_paths.py").read_text(encoding="utf-8"), namespace)
                environment = namespace["ollama_environment"]()
            self.assertEqual(namespace["OLLAMA_URL"], "http://127.0.0.1:11435")
            self.assertEqual(environment["OLLAMA_HOST"], "127.0.0.1:11435")
            self.assertEqual(Path(environment["OLLAMA_MODELS"]), folder / "data/BabelDOC Local/models")

    def test_model_download_requires_success_and_nonempty_inference(self):
        for events, content, succeeds in [
            ([{"status": "success"}], "你好", True),
            ([{"status": "pulling manifest"}], "你好", False),
            ([{"error": "network failure"}], "你好", False),
            ([{"status": "success"}], "", False),
        ]:
            with self.subTest(events=events, content=content):
                def respond(request):
                    if request.url.path == "/api/pull":
                        return httpx.Response(200, text="\n".join(json.dumps(event) for event in events))
                    if request.url.path == "/api/show":
                        return httpx.Response(200, json={"license": "model license"})
                    return httpx.Response(200, json={"message": {"content": content}})

                with tempfile.TemporaryDirectory(dir=ROOT / "runtime") as directory:
                    folder = Path(directory)
                    (folder / "models").mkdir()
                    client = httpx.Client(base_url="http://127.0.0.1:11435", transport=httpx.MockTransport(respond))
                    with patch.object(installer_runtime.httpx, "Client", return_value=client), \
                            patch.object(installer_runtime, "DATA_ROOT", folder), \
                            patch.object(installer_runtime, "PRIVATE_OLLAMA", True), \
                            patch.object(installer_runtime, "progress"):
                        if succeeds:
                            installer_runtime.prepare_model()
                            self.assertEqual((folder / "models/Gemma-LICENSE.txt").read_text(), "model license")
                        else:
                            with self.assertRaises(RuntimeError):
                                installer_runtime.prepare_model()
