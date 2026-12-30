"""Detect suspicious empty paragraph results in BabelDOC's own tracking data."""
import json
from pathlib import Path
import re


def review_translation(folder):
    report = {}
    try:
        counters = json.loads((Path(folder) / "work" / "local-quality.json").read_text(encoding="utf-8"))
        for key in ("guard_failures", "guard_retries", "proofread_segments", "proofread_fallbacks"):
            if isinstance(counters, dict) and type(counters.get(key)) is int and counters[key] > 0:
                report[key] = counters[key]
    except (OSError, ValueError):
        pass
    paths = list(Path(folder).glob("work/**/translate_tracking.json"))
    if not paths:
        return {**report, "checked": False, "empty_paragraphs": 0, "checked_paragraphs": 0}
    paragraphs = {}

    def collect(value):
        if isinstance(value, dict):
            if "llm_translate_trackers" in value and isinstance(value.get("input"), str):
                source = value["input"]
                # Avoid counting short labels, names and formula-only entries.
                if (len(re.findall(r"[^\W\d_]{2,}", source)) >= 12
                        or len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", source)) >= 25):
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
        return {**report, "checked": False, "empty_paragraphs": 0, "checked_paragraphs": 0}
    return {**report, "checked": True, "empty_paragraphs": sum(not value for value in paragraphs.values()),
            "checked_paragraphs": len(paragraphs)}


def completion_message(quality):
    if quality.get("empty_paragraphs") or quality.get("guard_failures"):
        findings = []
        if quality.get("empty_paragraphs"):
            findings.append(f"{quality['empty_paragraphs']} 段較長文字的譯文為空")
        if quality.get("guard_failures"):
            findings.append(f"{quality['guard_failures']} 次單段翻譯未通過檢查")
        return "已產生 PDF，但" + "、".join(findings) + "，疑似漏翻，請對照原文確認。"
    if quality.get("proofread_fallbacks"):
        return f"翻譯完成。{quality['proofread_fallbacks']} 個片段未能通過校對，已保留初譯，請對照原文確認。"
    return "翻譯完成，可以預覽或下載 PDF。"
