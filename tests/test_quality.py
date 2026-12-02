import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from quality import review_translation, completion_message


class QualityTests(unittest.TestCase):
    def test_empty_long_translation_is_reported_but_duplicate_is_counted_once(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "runtime") as temporary:
            folder=Path(temporary).resolve()
            self.assertTrue(folder.is_relative_to((ROOT / "runtime").resolve()))
            work=folder/"work/input"; work.mkdir(parents=True)
            source="This is a sufficiently long paragraph which should be translated into Traditional Chinese for the reader."
            missing={"input":source,"output":"","llm_translate_trackers":[]}
            normal={"input":source+" Another sentence.","output":"這是一段中文譯文。","llm_translate_trackers":[]}
            label={"input":"Figure 1","output":"","llm_translate_trackers":[]}
            data={"page":[{"paragraph":[missing,normal,label]}],"cross_page":[{"paragraph":[missing]}]}
            (work/"translate_tracking.json").write_text(json.dumps(data),encoding="utf-8")
            result=review_translation(folder)
            self.assertTrue(result["checked"])
            self.assertEqual(result["empty_paragraphs"],1)
            self.assertEqual(result["checked_paragraphs"],2)
            self.assertIn("疑似漏翻",completion_message(result))

    def test_missing_tracking_is_not_claimed_as_checked(self):
        self.assertFalse(review_translation(ROOT/"runtime/nonexistent-quality-test")["checked"])


if __name__=="__main__":
    unittest.main()
