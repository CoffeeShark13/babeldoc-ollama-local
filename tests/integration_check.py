"""Exercise the real local GUI API, Ollama inference, and both PDF output layouts."""
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import httpx
import pymupdf

client = httpx.Client(base_url="http://127.0.0.1:7860", trust_env=False, timeout=240)
page = client.get("/")
page.raise_for_status()
token = re.search(r'name="local-token" content="([^"]+)"', page.text).group(1)
client.headers["X-Local-Token"] = token
models = client.get("/api/models").json()["models"]
assert any(m["name"] == "gemma4:12b" for m in models), models
print("Gemma 4 12B available", flush=True)
test = client.post("/api/test", json={"model": "gemma4:12b"})
test.raise_for_status()
print("Model test:", test.json()["text"], flush=True)
assert re.search(r"[\u4e00-\u9fff]", test.json()["text"])
report = {"model": "gemma4:12b", "model_test": test.json()["text"], "jobs": []}
for layout in ("side-by-side", "alternating"):
    with (ROOT / "runtime/test-fixtures/sample.pdf").open("rb") as source:
        response = client.post("/api/jobs", files={"file": ("sample.pdf", source, "application/pdf")},
                               data={"model": "gemma4:12b", "lang_in": "en", "lang_out": "zh-TW", "pages": "1", "layout": layout})
    response.raise_for_status()
    job = response.json()
    print("Started", layout, job["id"], flush=True)
    deadline = time.monotonic() + 600
    previous = None
    while time.monotonic() < deadline:
        response = client.get("/api/jobs/" + job["id"])
        response.raise_for_status()
        job = response.json()
        state = (job["status"], job["progress"], job["stage"])
        if state != previous:
            print(state, flush=True)
            previous = state
        if job["status"] not in {"queued", "running"}:
            break
        time.sleep(3)
    assert job["status"] == "completed", json.dumps(job, ensure_ascii=False)
    output_report = []
    for output in job["outputs"]:
        response = client.get(output["url"] + "?download=1")
        response.raise_for_status()
        assert response.headers["content-type"].startswith("application/pdf")
        assert "attachment" in response.headers["content-disposition"]
        with pymupdf.open(stream=response.content, filetype="pdf") as pdf:
            text = "\n".join(p.get_text() for p in pdf)
            assert re.search(r"[\u4e00-\u9fff]", text), text
            if output["kind"] == "mono":
                assert len(pdf) == 1
                assert abs(pdf[0].rect.width - 595) < 1
            elif layout == "alternating":
                assert len(pdf) == 2
            else:
                assert len(pdf) == 1
                assert abs(pdf[0].rect.width - 1190) < 1
            output_report.append({"kind": output["kind"], "pages": len(pdf), "size": len(response.content), "text": text})
    report["jobs"].append({"id": job["id"], "layout": layout, "outputs": output_report})
    (ROOT / "runtime/integration-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Verified outputs:", layout, flush=True)
client.close()
print("Integration checks passed.", flush=True)
