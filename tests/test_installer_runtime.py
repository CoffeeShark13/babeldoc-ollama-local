import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx

import installer_runtime


ROOT = Path(__file__).resolve().parents[1]


class InstallerRuntimeTests(unittest.TestCase):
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
                            patch.object(installer_runtime, "progress"):
                        if succeeds:
                            installer_runtime.prepare_model()
                            self.assertEqual((folder / "models/Gemma-LICENSE.txt").read_text(), "model license")
                        else:
                            with self.assertRaises(RuntimeError):
                                installer_runtime.prepare_model()
