import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import httpx

from quality import completion_message, review_translation
from translation_guard import (
    BATCH_MARKER, SINGLE_MARKER, TOKEN, InvalidReply, install_translation_guard, split_source,
)


class Translator:
    def __init__(self, model="local", reasoning="none"):
        self.model = model
        self.lang_in, self.lang_out, self.reasoning = "en", "zh-TW", reasoning
        self.prompt_token_count, self.completion_token_count, self.token_count = Mock(), Mock(), Mock()
        self.settings = {}

    def add_cache_impact_parameters(self, key, value):
        self.settings[key] = value


def complete(outputs):
    content = [{"id": i, "output": output} for i, output in enumerate(outputs)]
    return {"done": True, "done_reason": "stop", "message": {"content": json.dumps(content)}}


class TranslationGuardTests(unittest.TestCase):
    def setup_guard(self, handler, *, proofread=False, reasoning="none", limit=50000, context=8192):
        self.calls = []

        def respond(request):
            self.assertEqual(request.url.host, "127.0.0.1")
            if request.url.path == "/api/show":
                return httpx.Response(200, json={"model_info": {"general.architecture": "demo",
                                                                "demo.context_length": context}})
            self.assertEqual(request.url.path, "/api/chat")
            data = json.loads(request.content)
            self.calls.append(data)
            return httpx.Response(200, json=handler(data))

        client = httpx.Client(base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(respond))
        self.addCleanup(client.close)
        cli = SimpleNamespace(OpenAITranslator=Translator)
        self.stats = install_translation_guard(cli, limit, proofread)
        with patch("translation_guard.httpx.Client", return_value=client):
            self.translator = cli.OpenAITranslator(reasoning=reasoning)

    def batch(self, *sources):
        rows = [{"id": i, "input": text} for i, text in enumerate(sources)]
        output = self.translator.do_llm_translate("Role" + BATCH_MARKER + json.dumps(rows),
                                                  {"request_json_mode": True})
        return [row["output"] for row in json.loads(output)]

    def test_length_stopped_nonempty_response_retries_without_reasoning(self):
        replies = iter([dict(complete(["半段"]), done_reason="length"), complete(["完整的譯文"])])
        self.setup_guard(lambda _: next(replies), reasoning=None, context=4096)
        self.assertIsNone(self.translator.do_llm_translate(None))
        self.assertEqual(self.batch("The complete text"), ["完整的譯文"])
        self.assertNotIn("think", self.calls[0])
        self.assertFalse(self.calls[1]["think"])
        self.assertEqual(self.calls[0]["options"]["num_ctx"], 4096)
        self.assertLess(self.calls[0]["options"]["num_predict"], 4096)
        self.assertEqual(self.stats["guard_retries"], 1)

    def test_distinct_proofreading_request_and_invalid_revision_keeps_draft(self):
        replies = iter([complete(["公式 {v1} 使用 12 個樣本。"]), complete(["公式 {v1} 使用 20 個樣本。"])])
        self.setup_guard(lambda _: next(replies), proofread=True, reasoning=None)
        self.assertEqual(self.batch("The formula {v1} uses 12 samples."), ["公式 {v1} 使用 12 個樣本。"])
        revision = self.calls[1]
        self.assertFalse(revision["think"])
        self.assertEqual(len(revision["messages"]), 2)
        self.assertEqual(json.loads(revision["messages"][-1]["content"])["paragraphs"][0]["draft"],
                         "公式 {v1} 使用 12 個樣本。")
        self.assertTrue(self.translator.settings["local_proofread"])
        self.assertEqual(self.stats["proofread_fallbacks"], 1)

    def test_invalid_batch_ids_are_not_used_and_reordered_result_maps_to_source(self):
        bad = complete([])
        bad["message"]["content"] = '[{"id":0,"output":"甲"},{"id":0,"output":"乙"}]'
        good = complete([])
        good["message"]["content"] = '[{"id":1,"output":"乙"},{"id":0,"output":"甲"}]'
        replies = iter([bad, good])
        self.setup_guard(lambda _: next(replies))
        self.assertEqual(self.batch("A", "B"), ["甲", "乙"])
        self.assertEqual(len(self.calls), 2)

    def test_split_retains_input_and_complete_markers_and_bounds_each_request(self):
        phrase = "Look at <style id='123'>these</style> examples {v5}. 這裡是例子。"
        source = phrase * 25
        pieces = split_source(source, 133)
        self.assertEqual("".join(pieces), source)
        self.assertEqual([token for piece in pieces for token in TOKEN.findall(piece)], TOKEN.findall(source))
        self.assertTrue(all(len(piece.encode()) <= 133 for piece in pieces))

        def respond(data):
            payload = json.loads(data["messages"][1]["content"])
            segment = payload["paragraphs"][0]["input"]
            return complete([segment.replace("Look at", "請看")])

        self.setup_guard(respond, limit=2048)
        translated = self.batch(source)[0]
        self.assertGreater(len(self.calls), 1)
        self.assertEqual(translated.count("請看"), 25)
        self.assertEqual(TOKEN.findall(translated), TOKEN.findall(source))
        self.assertTrue(all(request["options"]["num_predict"] <= 2048 for request in self.calls))
        self.assertIn("Before:", json.loads(self.calls[-1]["messages"][1]["content"])["context"])

    def test_failed_single_paragraph_is_reported_even_when_upstream_passes_through_source(self):
        self.setup_guard(lambda _: complete(["遺失公式"]))
        with self.assertRaises(InvalidReply):
            self.translator.do_llm_translate("Role" + SINGLE_MARKER + "Equation {v2}")
        with TemporaryDirectory() as folder:
            work = Path(folder) / "work"
            work.mkdir()
            (work / "local-quality.json").write_text(json.dumps(self.stats))
            report = review_translation(folder)
            self.assertEqual(report["guard_failures"], 1)
            self.assertIn("疑似漏翻", completion_message(report))

    def test_bad_proofreader_reply_does_not_replace_translation(self):
        replies = iter([complete(["研究結果。"]), {"done": True, "done_reason": "length"}])
        self.setup_guard(lambda _: next(replies), proofread=True)
        self.assertEqual(self.batch("Study results."), ["研究結果。"])
        self.assertIn("保留初譯", completion_message(self.stats))

    def test_cut_off_review_retries_pairs_by_id_without_retranslating_drafts(self):
        def reply(data):
            rows = json.loads(data["messages"][1]["content"])["paragraphs"]
            if "draft" not in rows[0]:
                self.assertEqual(len(rows), 2)
                return complete(["初譯甲", "初譯乙"])
            if len(rows) > 1:
                return {"done": True, "done_reason": "length"}
            row = rows[0]
            self.assertEqual(row["draft"], ["初譯甲", "初譯乙"][row["id"]])
            result = complete([])
            result["message"]["content"] = json.dumps([{"id": row["id"], "output": row["draft"] + "。"}])
            return result

        self.setup_guard(reply, proofread=True)
        self.assertEqual(self.batch("First.", "Second."), ["初譯甲。", "初譯乙。"])
        self.assertEqual(self.stats["proofread_segments"], 2)
        self.assertEqual(self.stats["proofread_fallbacks"], 0)

    def test_non_english_missing_paragraph_is_detected(self):
        with TemporaryDirectory() as folder:
            work = Path(folder) / "work"
            work.mkdir()
            (work / "translate_tracking.json").write_text(json.dumps({
                "input": "我們正在評估多語言論文中的翻譯完整性以及長篇文章的段落漏譯問題。",
                "output": None, "llm_translate_trackers": [],
            }))
            self.assertEqual(review_translation(folder)["empty_paragraphs"], 1)
