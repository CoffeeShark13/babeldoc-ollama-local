from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from output_budget import install_output_budget, parse_output_limit


class OutputBudgetTests(unittest.TestCase):
    def test_budget_reaches_sdk_and_changes_cache_namespace(self):
        create=Mock(return_value="model-response")
        class Translator:
            def __init__(self):
                self.client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
                self.parameters={}
            def add_cache_impact_parameters(self,key,value):
                self.parameters[key]=value
        cli=SimpleNamespace(OpenAITranslator=Translator)
        install_output_budget(cli,8192)
        translator=cli.OpenAITranslator()
        result=translator.client.chat.completions.create(model="gemma4:12b",max_tokens=2048,messages=[{"role":"user","content":"translate"}])
        self.assertEqual(result,"model-response")
        self.assertEqual(create.call_args.kwargs["max_tokens"],8192)
        self.assertEqual(translator.parameters["local_max_output_tokens"],8192)
        self.assertEqual(create.call_args.kwargs["model"],"gemma4:12b")

    def test_rejects_unbounded_values(self):
        for value in [0,-1,99999999,"invalid"]:
            with self.subTest(value=value),self.assertRaises((ValueError,TypeError)):
                parse_output_limit(value)
