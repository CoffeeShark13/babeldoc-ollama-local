import hashlib
import io
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from flask import Flask
import httpx

import updates


PAYLOAD = b"mock Windows installer"
RELEASE = updates.Release("1.10.0", len(PAYLOAD), hashlib.sha256(PAYLOAD).hexdigest())
HTTP_CLIENT = httpx.Client


def mock_client(handler):
    return patch.object(
        updates.httpx, "Client",
        side_effect=lambda **kwargs: HTTP_CLIENT(transport=httpx.MockTransport(handler), **kwargs),
    )


def metadata():
    return dict(
        tag_name="v1.10.0", draft=False, prerelease=False,
        assets=[dict(name=updates.INSTALLER, state="uploaded", size=RELEASE.size,
                     digest=f"sha256:{RELEASE.sha256}", browser_download_url=RELEASE.download_url)],
    )


class UpdateTests(unittest.TestCase):
    def test_check_requires_stable_release_and_exact_verified_asset(self):
        data = metadata()

        def github(request):
            self.assertEqual(str(request.url), updates.LATEST_API)
            return httpx.Response(200, json=data)

        with mock_client(github):
            self.assertEqual(updates.latest_release(), RELEASE)
            for fields in (dict(prerelease=True), dict(draft=True), dict(tag_name="v1.11.0-rc"),
                           dict(tag_name="v1.10.0/../other"), dict(assets=[])):
                data = {**metadata(), **fields}
                with self.subTest(fields=fields), self.assertRaises(updates.UpdateError):
                    updates.latest_release()
            for fields in (dict(state="new"), dict(size=0), dict(size=updates.MAX_SIZE + 1),
                           dict(digest=None), dict(browser_download_url="https://github.com/other/file.exe")):
                data = metadata()
                data["assets"][0].update(fields)
                with self.subTest(fields=fields), self.assertRaises(updates.UpdateError):
                    updates.latest_release()

    def test_redirects_blocked_before_contacting_unknown_host(self):
        for location in ("https://example.com/file", "http://release-assets.githubusercontent.com/file",
                         "https://127.0.0.1/download", "https://github.com/other/file"):
            visited = []

            def github(request):
                visited.append(str(request.url))
                return httpx.Response(302, headers={"Location": location})

            with self.subTest(location=location), mock_client(github), self.assertRaises(updates.UpdateError):
                updates.download(RELEASE, io.BytesIO(), lambda _: None)
            self.assertEqual(visited, [RELEASE.download_url])

    def make_client(self, installed=True, current="1.9.0", busy=lambda: False):
        flask_app = Flask(__name__)
        self.enterContext(patch.object(updates, "INSTALLED", installed))
        temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(updates, "UPDATE_DIR", temp))
        self.enterContext(patch.object(updates, "latest_release", return_value=RELEASE))
        updates.register_updates(flask_app, current, threading.RLock(), busy)
        self.client = flask_app.test_client()
        self.assertEqual(self.client.get("/api/updates").json["state"], "idle")
        self.assertEqual(self.client.post("/api/updates/install").status_code, 409)
        self.assertEqual(self.client.post("/api/updates/check").json["state"], "checking")
        return self.wait_status("checking")

    def wait_status(self, *pending):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            status = self.client.get("/api/updates").json
            if status["state"] not in pending:
                return status
            time.sleep(0.01)
        self.fail(f"Update thread did not leave {pending}")

    def test_only_newer_installed_release_can_update_when_idle(self):
        with patch.object(updates, "run_installer") as installer:
            for kwargs, expected in (({"installed": False}, "available"), ({"current": "1.11.0"}, "current"),
                                     ({"current": "1.10.0"}, "current"), ({"busy": lambda: True}, "available")):
                with self.subTest(kwargs=kwargs):
                    self.assertEqual(self.make_client(**kwargs)["state"], expected)
                    self.assertEqual(self.client.post("/api/updates/install").status_code, 409)
                    self.assertFalse(self.client.application.config["UPDATE_IN_PROGRESS"])
            installer.assert_not_called()

    def test_corruption_or_truncation_never_runs_installer_and_releases_queue(self):
        for body in (PAYLOAD + b"!", PAYLOAD[:-1], b"X" + PAYLOAD[1:]):
            with self.subTest(body=body), mock_client(lambda _: httpx.Response(200, content=body)), \
                    patch.object(updates, "run_installer") as installer:
                self.assertEqual(self.make_client()["state"], "available")
                self.assertEqual(self.client.post("/api/updates/install").json["state"], "downloading")
                status = self.wait_status("downloading")
                self.assertEqual(status["state"], "error")
                self.assertFalse(self.client.application.config["UPDATE_IN_PROGRESS"])
                self.assertEqual(list(updates.UPDATE_DIR.iterdir()), [])
                installer.assert_not_called()

    def test_valid_download_exclusive_until_wizard_cancelled(self):
        wizard_closed = threading.Event()
        cdn = "https://release-assets.githubusercontent.com/project/file"

        def github(request):
            if str(request.url) == RELEASE.download_url:
                return httpx.Response(302, headers={"Location": cdn})
            self.assertEqual(str(request.url), cdn)
            return httpx.Response(200, content=PAYLOAD)

        with mock_client(github), patch.object(subprocess, "Popen") as launch:
            launch.return_value.wait.side_effect = lambda: wizard_closed.wait(5)
            self.assertEqual(self.make_client()["state"], "available")
            self.assertEqual(self.client.post("/api/updates/install").json["state"], "downloading")
            try:
                status = self.wait_status("downloading")
                self.assertEqual(status["state"], "installing", status)
                self.assertEqual(status["downloaded"], RELEASE.size)
                self.assertTrue(self.client.application.config["UPDATE_IN_PROGRESS"])
                self.assertEqual(self.client.post("/api/updates/install").status_code, 409)
                self.assertEqual(self.client.post("/api/updates/check").json["state"], "installing")
                args = launch.call_args.args[0]
                self.assertEqual(Path(args[0]).read_bytes(), PAYLOAD)
                self.assertIn(f"/DIR={updates.ROOT}", args)
                self.assertIn(f"/OLLAMAMODE={updates.OLLAMA_MODE}", args)
                self.assertIn("/UPDATE=1", args)
                self.assertEqual(launch.call_args.kwargs["creationflags"], subprocess.CREATE_BREAKAWAY_FROM_JOB)
            finally:
                wizard_closed.set()
            self.assertEqual(self.wait_status("installing")["state"], "error")
            self.assertFalse(self.client.application.config["UPDATE_IN_PROGRESS"])
            self.assertEqual(list(updates.UPDATE_DIR.iterdir()), [])
