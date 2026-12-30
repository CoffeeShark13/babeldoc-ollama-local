"""Check the project's stable GitHub release and hand off to its Windows wizard."""
from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading

from flask import abort, jsonify
import httpx

from app_paths import INSTALLED, OLLAMA_MODE, ROOT, RUNTIME

REPOSITORY = "CoffeeShark13/babeldoc-ollama-local"
LATEST_API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
RELEASES = f"https://github.com/{REPOSITORY}/releases"
INSTALLER = "BabelDOC-Local-install-x64.exe"
UPDATE_DIR = RUNTIME / "updates"
MAX_SIZE = 1024 * 1024 * 1024


class UpdateError(Exception):
    """Safe, localised error message to show in the GUI."""


def version_key(value: str) -> tuple[int, ...]:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,9}){2}", value):
        raise UpdateError("GitHub 發行版本格式不符，請查看版本說明。")
    return tuple(map(int, value.split(".")))


@dataclass(frozen=True)
class Release:
    version: str
    size: int
    sha256: str

    @property
    def download_url(self):
        return f"{RELEASES}/download/v{self.version}/{INSTALLER}"


def latest_release() -> Release:
    with httpx.Client(trust_env=False, timeout=15) as client:
        response = client.get(LATEST_API, headers={"Accept": "application/vnd.github+json"})
        response.raise_for_status()
        data = response.json()
    tag = data.get("tag_name")
    if (data.get("draft") is not False or data.get("prerelease") is not False
            or not isinstance(tag, str) or not tag.startswith("v")):
        raise UpdateError("找不到可用的正式版，請查看 GitHub 發行頁。")
    version_key(tag[1:])
    assets = [item for item in data.get("assets", []) if item.get("name") == INSTALLER]
    if len(assets) != 1 or assets[0].get("state") != "uploaded":
        raise UpdateError("這個版本尚未提供完整的 Windows 安裝檔。")
    asset = assets[0]
    size, digest = asset.get("size"), asset.get("digest")
    if (type(size) is not int or not 0 < size <= MAX_SIZE or not isinstance(digest, str)
            or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest)):
        raise UpdateError("缺少可驗證的安裝檔大小或 SHA-256，已停用自動安裝。")
    release = Release(tag[1:], size, digest[7:])
    if asset.get("browser_download_url") != release.download_url:
        raise UpdateError("安裝檔來源與專案發行頁不符，已停止更新。")
    return release


def download(release, stream, progress):
    def restrict_redirect(request):
        url = request.url
        cdn = url.host in {"release-assets.githubusercontent.com", "objects.githubusercontent.com"}
        if (url.scheme != "https" or url.port not in {None, 443} or url.userinfo
                or (str(url) != release.download_url and not cdn)):
            raise UpdateError("GitHub 轉址來源不符，已停止下載。")

    digest = hashlib.sha256()
    count = 0
    with httpx.Client(trust_env=False, timeout=45, follow_redirects=True, max_redirects=3,
                      event_hooks={"request": [restrict_redirect]}) as client:
        with client.stream("GET", release.download_url) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes(chunk_size=256 * 1024):
                count += len(chunk)
                if count > release.size:
                    raise UpdateError("下載檔案超過公布的大小，已停止下載。")
                stream.write(chunk)
                digest.update(chunk)
                progress(count)
    if count != release.size or digest.hexdigest() != release.sha256:
        raise UpdateError("下載大小或 SHA-256 不符，已捨棄檔案。請重新檢查更新。")


def run_installer(path: Path):
    # The wizard must outlive the launcher Job Object it stops during an upgrade.
    # Use the existing install directory and mode, with a visible confirmation UI.
    return subprocess.Popen(
        [str(path), f"/DIR={ROOT}", f"/OLLAMAMODE={OLLAMA_MODE}", "/UPDATE=1", "/NORESTART"],
        cwd=path.parent, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_BREAKAWAY_FROM_JOB,
    )


def register_updates(app, version, lock, busy):
    """Register behind the existing local-host, origin and X-Local-Token checks."""
    current = version_key(version)
    release = None
    status = dict(state="idle", current_version=version, latest_version=None, installed=INSTALLED,
                  release_url=f"{RELEASES}/latest", download_url=f"{RELEASES}/latest/download/{INSTALLER}",
                  message="可從 GitHub 檢查正式版更新。", downloaded=0, total=0)
    app.config["UPDATE_IN_PROGRESS"] = False
    if INSTALLED and UPDATE_DIR.is_dir():
        # A successful upgrade closes the server before its finally block runs.
        for path in UPDATE_DIR.glob("BabelDOC-update-*"):
            if re.fullmatch(r"BabelDOC-update-[a-z0-9_]{8}\.(?:part|exe)", path.name):
                with suppress(OSError):
                    path.unlink()

    def check():
        nonlocal release
        candidate = latest_release()
        available = version_key(candidate.version) > current
        message = "目前已是最新版本。"
        if available:
            message = ("有新版本可用。安裝檔尚未簽章，下載後會比對 GitHub 公布的 SHA-256。"
                       if INSTALLED else "目前使用原始碼版。請先停止服務，再用 git pull --ff-only 更新 Git 專案，或下載新版原始碼。")
        with lock:
            release = candidate
            status.update(state="available" if available else "current", message=message,
                          latest_version=candidate.version, total=candidate.size,
                          release_url=f"{RELEASES}/tag/v{candidate.version}", download_url=candidate.download_url)

    def progress(count):
        with lock:
            status.update(downloaded=count)

    def install():
        UPDATE_DIR.mkdir(parents=True, exist_ok=True)
        path = None
        try:
            with tempfile.NamedTemporaryFile(dir=UPDATE_DIR, prefix="BabelDOC-update-",
                                             suffix=".part", delete=False) as stream:
                path = Path(stream.name)
                download(release, stream, progress)
            if os.name == "nt":
                # Preserve the Internet zone on filesystems that support NTFS streams.
                with suppress(OSError):
                    Path(str(path) + ":Zone.Identifier").write_text(
                        "[ZoneTransfer]\nZoneId=3\n", encoding="ascii")
            path = path.rename(path.with_suffix(".exe"))
            with lock:
                if busy():
                    raise UpdateError("有翻譯工作待完成，已取消更新。")
                installer = run_installer(path)
                status.update(state="installing", message="驗證通過，請在安裝精靈中完成更新。更新後請重新開啟程式。")
            # On success the installer closes this process. If the user cancels
            # before that, release the queue and let them use the current version.
            installer.wait()
            raise UpdateError("安裝精靈已關閉，仍在使用目前版本。可重新檢查更新。")
        finally:
            if path is not None:
                with suppress(OSError):
                    path.unlink()

    def run(action):
        try:
            action()
        except Exception as exc:
            message = str(exc) if isinstance(exc, UpdateError) else (
                "無法讀取 GitHub 版本資訊，請檢查網路或稍後再試。" if action == check else
                "下載或啟動安裝檔失敗。請檢查網路、可用空間與 Windows 安全性，或從發行頁手動更新。")
            with lock:
                if action == install:
                    app.config["UPDATE_IN_PROGRESS"] = False
                status.update(state="error", message=message)

    @app.get("/api/updates")
    def update_status():
        with lock:
            return jsonify(status)

    @app.post("/api/updates/check")
    def update_check():
        with lock:
            if status["state"] not in {"checking", "downloading", "installing"}:
                status.update(state="checking", message="正在檢查 GitHub 正式版…", downloaded=0, total=0)
                threading.Thread(target=run, args=(check,), daemon=True).start()
            return jsonify(status)

    @app.post("/api/updates/install")
    def update_install():
        with lock:
            if not INSTALLED:
                abort(409, "原始碼版請先停止服務，從 GitHub 更新原始碼。")
            if status["state"] != "available" or release is None or version_key(release.version) <= current:
                abort(409, "請先檢查是否有可用的新版本。")
            if busy():
                abort(409, "請等所有翻譯完成，或先停止工作並清空佇列，再執行更新。")
            app.config["UPDATE_IN_PROGRESS"] = True
            status.update(state="downloading", message="正在下載並驗證安裝檔…", downloaded=0)
            threading.Thread(target=run, args=(install,), daemon=True).start()
            return jsonify(status)
