"""End-to-end CLI regressions with bounded offline provider responses."""

import io
import json
import os
import runpy
import unittest
from unittest.mock import Mock, patch

import torch

import config
import main


def detection(value):
    return json.dumps(dict.fromkeys(config.TOXICITY_LABELS, value))


def rewrite(value):
    return json.dumps(dict(success=True, has_meaning=True, error_message="", revised_comment=value))


class LimitsTests(unittest.TestCase):
    def run_cli(self, outputs, expected_error=None):
        language = Mock(return_value=Mock(logits=torch.tensor([[1.0]])))
        language.config.id2label = {0: "en"}
        with (
            patch.multiple(config, TOXICITY_BACKEND="openai", DETOXIFY_BACKEND="openai"),
            patch.dict(os.environ, {"OPENAI_API_KEY": "offline"}),
            patch("logging.basicConfig"),
            patch("time.sleep"),
            patch("builtins.input", return_value="original"),
            patch("openai.OpenAI") as client,
            patch.object(main.AutoTokenizer, "from_pretrained") as tokenizer,
            patch.object(
                main.AutoModelForSequenceClassification, "from_pretrained", return_value=language
            ),
            patch("sys.stdout", new_callable=io.StringIO) as out,
            patch("sys.stderr", new_callable=io.StringIO) as err,
        ):
            tokenizer.return_value.return_value = {}
            create = client.return_value.chat.completions.create
            create.side_effect = [Mock(choices=[Mock(message=Mock(content=x))]) for x in outputs]
            if expected_error:
                with self.assertRaises(SystemExit) as exit_info:
                    runpy.run_path(main.__file__, run_name="__main__")
                self.assertNotEqual(exit_info.exception.code, 0)
                self.assertEqual(out.getvalue(), "")
                self.assertIn(expected_error, err.getvalue())
            else:
                runpy.run_path(main.__file__, run_name="__main__")
                self.assertEqual(out.getvalue().strip(), "Comment: final")
            return [
                c.kwargs["response_format"]["json_schema"]["name"] for c in create.call_args_list
            ]

    def test_invalid_detection_never_approves(self):
        self.assertEqual(self.run_cli(["{}"] * 3, "Detection failed"), ["toxicity_reply"] * 3)

    def test_detection_failure_after_rewrite_withholds_candidate(self):
        calls = self.run_cli(
            [detection(1), rewrite("unchecked")] + ["invalid"] * 3, "Detection failed"
        )
        self.assertEqual(calls.count("llm_reply"), 1)

    def test_persistent_toxicity_stops_after_three_rewrites(self):
        # A fourth rewrite and a clean answer would let the original unbounded loop exit.
        calls = self.run_cli([detection(1), rewrite("same")] * 4 + [detection(0)], "Rewrite limit")
        self.assertEqual(calls, ["toxicity_reply", "llm_reply"] * 3 + ["toxicity_reply"])

    def test_last_permitted_rewrite_is_checked(self):
        calls = self.run_cli([detection(1), rewrite("final")] * 3 + [detection(0)])
        self.assertEqual(len(calls), 7)


class PipelineTests(unittest.TestCase):
    def test_missing_client_is_not_clean(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            detector = main.OpenAIToxicityDetector()
        with self.assertRaises(main.DetectionError):
            detector.predict("input")

    def test_invalid_labels(self):
        local = object.__new__(main.LocalLLMBackend)
        for value in (2, -1, False, "0", 0.1):
            with self.subTest(value=value):
                local._generate = Mock(return_value=detection(value))
                with self.assertRaises(main.DetectionError):
                    local.predict_toxicity("text")

    def test_unavailable_detector_or_invalid_shape(self):
        rewrite_fn = Mock()
        for detect in [
            Mock(side_effect=OSError()),
            Mock(return_value=None),
            Mock(return_value=torch.zeros(1, 5)),
        ]:
            with self.assertRaises(main.DetectionError):
                main.detoxify_comment("text", detect, rewrite_fn)
        rewrite_fn.assert_not_called()

    def test_failed_and_successful_rewrites_share_budget(self):
        failed = config.LLMReply(
            success=False, has_meaning=False, revised_comment="", error_message="error"
        )
        success = config.LLMReply.model_validate_json(rewrite("second"))
        detect = Mock(return_value=torch.ones(1, 6))
        rewrite_fn = Mock(side_effect=[failed, success, failed])
        with self.assertRaises(main.RewriteError):
            main.detoxify_comment("first", detect, rewrite_fn)
        self.assertEqual(
            [c.args[0] for c in rewrite_fn.call_args_list], ["first", "first", "second"]
        )
        self.assertEqual(detect.call_count, 2)

    def test_zero_budget_still_allows_clean_original(self):
        rewrite_fn = Mock()
        result = main.detoxify_comment(
            "ok", lambda _: torch.zeros(1, 6), rewrite_fn, max_rewrites=0
        )
        self.assertEqual(result.revised_comment, "ok")
        rewrite_fn.assert_not_called()

    def test_nonfinite_classifier_scores_stop_detection(self):
        with (
            patch.object(main.AutoTokenizer, "from_pretrained") as tokenizer,
            patch.object(main.AutoModelForSequenceClassification, "from_pretrained") as load,
            patch.object(main, "DEVICE", "cpu"),
        ):
            tokenizer.return_value.return_value = {
                "input_ids": torch.ones(1, 1), "attention_mask": torch.ones(1, 1)
            }
            load.return_value.return_value.logits = torch.full((1, 6), float("nan"))
            with self.assertRaises(main.DetectionError):
                main.build_detector("classifier", None)("input")
