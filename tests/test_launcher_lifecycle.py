import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import psutil


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "win32", "Windows process lifetime and file locks")
class LauncherLifecycleTests(unittest.TestCase):
    def test_stop_and_launcher_exit_release_child_log_handles(self):
        for method in ("stop script", "launcher exit", "desktop parent exit"):
            with self.subTest(method=method), tempfile.TemporaryDirectory() as directory:
                folder = Path(directory)
                for name in ("app_paths.py", "windows_job.py", "model_profile.py"):
                    shutil.copyfile(ROOT / name, folder / name)
                source = (ROOT / "launcher.py").read_text(encoding="utf-8")
                # Replace the network checks with stand-ins while retaining the actual
                # process lifetime, state file, stop command, and redirected log handles.
                stubs = '''
def gui_ready():
    return (ROOT / "worker-ready").exists()

def ensure_ollama():
    with (LOGS / "ollama-launcher.log").open("a") as log:
        subprocess.Popen([sys.executable, str(ROOT / "child.py"), "ollama-ready"],
                         stdout=log, stderr=log)

def ensure_translation_profile():
    pass

'''
                (folder / "launcher.py").write_text(
                    source.replace('if __name__ == "__main__":', stubs + 'if __name__ == "__main__":'),
                    encoding="utf-8",
                )
                child = '''
import os, sys, time
from pathlib import Path
Path(__file__).with_name(sys.argv[1]).write_text(str(os.getpid()))
time.sleep(120)
'''
                (folder / "child.py").write_text(child, encoding="utf-8")
                (folder / "app.py").write_text('''
import subprocess, sys
from pathlib import Path
subprocess.run([sys.executable, str(Path(__file__).with_name("child.py")), "worker-ready"])
''', encoding="utf-8")
                command = [sys.executable, str(folder / "launcher.py")]
                launch = command + ["--no-browser"]
                if method == "desktop parent exit":
                    (folder / "desktop.py").write_text('''
import os, subprocess, sys, time
from pathlib import Path
subprocess.Popen([sys.executable, str(Path(__file__).with_name("launcher.py")),
                  "--no-browser", "--parent-pid", str(os.getpid())])
time.sleep(120)
''', encoding="utf-8")
                    launch = [sys.executable, str(folder / "desktop.py")]
                console = subprocess.Popen(launch, cwd=folder,
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                try:
                    deadline = time.monotonic() + 12
                    ready_files = [folder / name for name in ("ollama-ready", "worker-ready")]
                    while not all(path.exists() and path.stat().st_size for path in ready_files):
                        if console.poll() is not None:
                            self.fail(console.communicate()[0].decode(errors="replace"))
                        self.assertLess(time.monotonic(), deadline, "Launcher children did not start")
                        time.sleep(0.05)
                    owner = json.loads((folder / "runtime" / "server.json").read_text())
                    children = [psutil.Process(int(path.read_text())) for path in ready_files]
                    self.assertTrue(all(process.is_running() for process in children))
                    with self.assertRaises(PermissionError):
                        (folder / "logs" / "ollama-launcher.log").unlink()
                    if method == "stop script":
                        subprocess.run(command + ["--stop"], cwd=folder, check=True,
                                       capture_output=True, timeout=15)
                    elif method == "launcher exit":
                        psutil.Process(owner["pid"]).terminate()
                    else:
                        console.terminate()
                    console.wait(timeout=10)
                    _, alive = psutil.wait_procs(children, timeout=10)
                    self.assertFalse(alive, "A translation or Ollama child survived the launcher")
                    shutil.rmtree(folder / "logs")
                finally:
                    if console.poll() is None:
                        for process in reversed(psutil.Process(console.pid).children(recursive=True)):
                            try:
                                process.terminate()
                            except psutil.NoSuchProcess:
                                pass
                        console.kill()
                    console.communicate(timeout=10)
