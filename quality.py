"""Detect suspicious empty paragraph results in BabelDOC's own tracking data."""
import json
from pathlib import Path
import re


def review_translation(folder):
    paths = list(Path(folder).glob("work/**/translate_tracking.json"))
    if not paths:
        return {"checked": False, "empty_paragraphs": 0, "checked_paragraphs": 0}
    paragraphs = {}

    def collect(value):
        if isinstance(value, dict):
            if "llm_translate_trackers" in value and isinstance(value.get("input"), str):
                source = value["input"]
                # Avoid counting short labels, names and formula-only entries.
                if len(re.findall(r"[A-Za-z]{2,}", source)) >= 12:
                    paragraphs[source] = str(value.get("output") or "").strip()
            else:
                for child in value.values():
                    collect(child)
        elif isinstance(value, list):
            for child in value:
                collect(child)

    try:
        for path in paths:
            collect(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {"checked": False, "empty_paragraphs": 0, "checked_paragraphs": 0}
    return {"checked": True, "empty_paragraphs": sum(not value for value in paragraphs.values()),
            "checked_paragraphs": len(paragraphs)}


def completion_message(quality):
    if quality.get("empty_paragraphs"):
        return f"已產生 PDF，但偵測到 {quality['empty_paragraphs']} 段較長文字的譯文為空，疑似漏翻；請檢查後重新翻譯。"
    return "翻譯完成，可以預覽或下載 PDF。"
