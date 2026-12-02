"""Regression check using page 4 of the provided paper, which previously had empty translations."""
import json
from pathlib import Path
import re
import time

import httpx
import pymupdf

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/"runtime/jobs/12d48e87892c4ba4b7aa86e64a37cc56/input.pdf"
with httpx.Client(base_url="http://127.0.0.1:7860",trust_env=False,timeout=180) as client:
    token=re.search(r'name="local-token" content="([^"]+)"',client.get("/").text).group(1)
    client.headers["X-Local-Token"]=token
    with source.open("rb") as pdf:
        response=client.post("/api/jobs",files={"file":("Generative Agents - page 4 verification.pdf",pdf,"application/pdf")},
                             data={"model":"gemma4:12b-pdf64k","pages":"4","lang_in":"en","lang_out":"zh-TW","layout":"side-by-side"})
    response.raise_for_status()
    job=response.json()
    assert job.get("max_output_tokens")==50000,job
    print("Started regression job",job["id"],flush=True)
    previous=None
    for _ in range(200):
        job=client.get("/api/jobs/"+job["id"]).json()
        current=(job["status"],job["progress"],job["stage"])
        if current!=previous:
            print(current,flush=True);previous=current
        if job["status"] not in {"queued","running"}:break
        time.sleep(3)
    assert job["status"]=="completed",job
    assert job["quality"]["checked"] and job["quality"]["empty_paragraphs"]==0,job["quality"]
    log=(ROOT/"runtime/jobs"/job["id"]/"translation.log").read_text(encoding="utf-8")
    assert "Translation output limit: 50000 tokens" in log
    mono=next(o for o in job["outputs"] if o["kind"]=="mono")
    response=client.get(mono["url"])
    response.raise_for_status()
    with pymupdf.open(stream=response.content,filetype="pdf") as pdf:
        text="".join(page.get_text() for page in pdf)
        chinese=len(re.findall(r"[\u4e00-\u9fff]",text))
        assert chinese>1200,chinese
        pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.6,1.6)).save(ROOT/"runtime/pdf-review/page4-fixed.png")
    result={"job":job,"chinese_characters":chinese}
    (ROOT/"runtime/pdf-review/page4-fix-report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Page 4 verified:",job["quality"],"Chinese characters:",chinese,flush=True)
