"""Run the pinned BabelDOC CLI in an isolated process with GUI progress events."""
import contextlib
import argparse
import json
import os
from pathlib import Path
import sys
from app_paths import RUNTIME

HOME = RUNTIME / "home"
HOME.mkdir(parents=True, exist_ok=True)
# BabelDOC uses Path.home() for models, fonts, and the translation cache.
os.environ["USERPROFILE"] = str(HOME)
os.environ["HOME"] = str(HOME)
os.environ["PYTHONUTF8"] = "1"
os.environ["NO_PROXY"] = "127.0.0.1,localhost,::1"

# Anaconda can carry an old MSVC C++ runtime next to its Python executable.
# Prefer the already-installed Windows runtime for this worker process only.
# Keep handles alive. No DLLs are copied and no system files are changed.
_runtime_handles = []
if sys.platform == "win32":
    import ctypes
    system32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    for name in ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll"):
        _runtime_handles.append(ctypes.WinDLL(str(system32 / name)))


def main():
    if sys.argv[1:] == ["--prepare-assets"]:
        from babeldoc.assets.assets import warmup
        warmup()
        print("BabelDOC fonts and layout resources are ready.", flush=True)
        return
    if sys.argv[1:] == ["--check-runtime"]:
        import onnxruntime
        print("ONNX Runtime", onnxruntime.__version__, "loaded successfully", flush=True)
        import babeldoc.main
        print("BabelDOC translation worker loaded successfully", flush=True)
        return
    from output_budget import DEFAULT_OUTPUT_LIMIT, OUTPUT_LIMITS, install_output_budget
    from translation_guard import install_translation_guard
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--local-max-output-tokens", type=int, choices=OUTPUT_LIMITS, default=DEFAULT_OUTPUT_LIMIT)
    parser.add_argument("--local-proofread", action="store_true")
    local_options, remaining = parser.parse_known_args()
    sys.argv = [sys.argv[0], *remaining]
    import babeldoc.main as cli
    install_output_budget(cli, local_options.local_max_output_tokens)
    stats = install_translation_guard(cli, local_options.local_max_output_tokens, local_options.local_proofread)
    print(f"Translation output limit: {local_options.local_max_output_tokens} tokens", flush=True)

    def progress_handler_factory(config, show_log=False):
        def report(event):
            if event["type"] == "error":
                raise RuntimeError(str(event.get("error", "BabelDOC translation failed")))
            if event["type"].startswith("progress_"):
                payload = {key: event[key] for key in (
                    "type", "stage", "overall_progress", "stage_current", "stage_total"
                ) if key in event}
                print("@@progress " + json.dumps(payload, ensure_ascii=False), flush=True)
        return contextlib.nullcontext(), report

    cli.create_progress_handler = progress_handler_factory
    try:
        cli.cli()
    finally:
        if stats and "--working-dir" in remaining:
            work = Path(remaining[remaining.index("--working-dir") + 1])
            try:
                (work / "local-quality.json").write_text(json.dumps(stats), encoding="utf-8")
            except OSError as exc:
                print(f"Unable to save local translation report: {exc}", flush=True)


if __name__ == "__main__":
    main()
