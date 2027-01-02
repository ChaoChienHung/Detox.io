"""Offline backend contracts. No checkpoint, network, or API key needed."""

import io
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import torch

import config
import main


LABELS = ("toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate")


def response(text):
    message = Mock(content=text)
    return Mock(choices=[Mock(message=message)])


class ReplyTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "offline"}), patch.object(main, "OpenAI"):
            self.remote = main.OpenAIToxicityDetector(max_retries=2)
            self.rewriter = main.Agent()
        self.create = self.remote.client.chat.completions.create
        self.local = object.__new__(main.LocalLLMBackend)
        self.local.logger = Mock()

    def test_label_order_and_shape_for_both_providers(self):
        for label in LABELS:
            with self.subTest(label=label):
                expected = [int(key == label) for key in LABELS]
                data = json.dumps(dict(reversed(list(zip(LABELS, expected)))))
                self.create.return_value = response(data)
                self.local._generate = Mock(return_value="prefix " + data + " suffix")
                for result in (self.local.predict_toxicity("input"), self.remote.predict("input")):
                    self.assertEqual(result.tolist(), [expected])
                    self.assertEqual(str(result.dtype), "int64")
        schema = self.create.call_args.kwargs["response_format"]["json_schema"]
        self.assertTrue(schema["strict"])
        self.assertFalse(schema["schema"]["additionalProperties"])

    def test_invalid_local_output(self):
        for bad in ("no object", "{oops}", '{"toxic": 1}'):
            with self.subTest(bad=bad):
                self.local._generate = Mock(return_value=bad)
                with self.assertRaises(main.DetectionError):
                    self.local.predict_toxicity("input")

    @patch("main.time.sleep")
    def test_detection_retries_invalid_schema(self, sleep):
        valid = json.dumps(dict.fromkeys(LABELS, 1))
        self.create.side_effect = [response("{}"), response(valid)]
        self.assertEqual(self.remote.predict("input").tolist(), [[1] * 6])
        sleep.assert_called_once_with(1)

    @patch("main.time.sleep")
    def test_detection_exhausts_retries(self, sleep):
        self.create.side_effect = RuntimeError("offline")
        with self.assertRaises(main.DetectionError):
            self.remote.predict("input")
        sleep.assert_called_once_with(1)
        self.assertEqual(self.create.call_count, 2)

    def test_rewrite_rejects_invalid_schema_without_retry(self):
        create = self.rewriter.client.chat.completions.create
        create.return_value = response("{}")
        reply = self.rewriter.detoxify("original")
        self.assertFalse(reply.success)
        self.assertEqual(reply.revised_comment, "original")
        create.assert_called_once()

    def test_rewrite_valid_schema(self):
        self.rewriter.client.chat.completions.create.return_value = response(
            json.dumps(
                {
                    "success": True,
                    "has_meaning": True,
                    "error_message": "",
                    "revised_comment": "new",
                }
            )
        )
        self.assertEqual(self.rewriter.detoxify("original").revised_comment, "new")


class LoadingTests(unittest.TestCase):
    def test_local_model_override_and_nested_layout(self):
        with (
            TemporaryDirectory() as root,
            patch.object(main.AutoTokenizer, "from_pretrained") as tokenizer,
            patch.object(main.AutoModelForCausalLM, "from_pretrained") as model,
        ):
            nested = Path(root, "model")
            for override, expected in [("", root), ("", str(nested)), ("explicit", "explicit")]:
                main.LocalLLMBackend(run_dir=root, model_dir=override, max_new_tokens=4)
                self.assertEqual(tokenizer.call_args.args, (root,))
                self.assertEqual(model.call_args.args, (expected,))
                nested.mkdir(exist_ok=True)

    def test_classifier_cli_paths_and_threshold(self):
        with TemporaryDirectory() as root:
            for layout in ("missing", "flat", "nested"):
                checkpoint = Path(root, "run")
                if layout == "flat":
                    checkpoint.mkdir()
                if layout == "nested":
                    (checkpoint / "model").mkdir()
                with self.subTest(layout=layout):
                    self.run_cli(checkpoint, layout)

    def run_cli(self, checkpoint, layout):
        tokenizer = Mock(
            return_value={"input_ids": torch.tensor([[1]]), "attention_mask": torch.tensor([[1]])}
        )
        language = Mock(return_value=Mock(logits=torch.tensor([[1.0]])))
        language.config.id2label = {0: "en"}
        classifier = Mock()
        classifier.side_effect = [Mock(logits=torch.ones(1, 6)), Mock(logits=torch.zeros(1, 6))]
        with (
            patch.multiple(
                config,
                MODEL_PATH=str(checkpoint),
                DEVICE="cpu",
                THRESHOLD=0.5,
                TOXICITY_BACKEND="classifier",
                DETOXIFY_BACKEND="openai",
            ),
            patch.dict(os.environ, {"OPENAI_API_KEY": "offline"}),
            patch("logging.basicConfig"),
            patch("openai.OpenAI") as client,
            patch("builtins.input", return_value="original"),
            patch.object(main.AutoTokenizer, "from_pretrained", return_value=tokenizer) as tok,
            patch.object(
                main.AutoModelForSequenceClassification,
                "from_pretrained",
                side_effect=[classifier, language],
            ) as load,
            patch("sys.stdout", new_callable=io.StringIO) as out,
        ):
            client.return_value.chat.completions.create.return_value = response(
                json.dumps(
                    {
                        "success": True,
                        "has_meaning": True,
                        "error_message": "",
                        "revised_comment": "revised",
                    }
                )
            )
            runpy.run_path(main.__file__, run_name="__main__")
            self.assertEqual(out.getvalue().strip(), "Comment: revised")
            self.assertEqual(classifier.call_count, 2)
            self.assertEqual(
                tok.call_args_list[0].args[0],
                config.TOKENIZER if layout == "missing" else str(checkpoint),
            )
            expected = checkpoint / "model" if layout == "nested" else checkpoint
            self.assertEqual(
                load.call_args_list[0].args[0],
                config.MODEL if layout == "missing" else str(expected),
            )


class StrategyTests(unittest.TestCase):
    def run_detection(self, backend):
        language = Mock(return_value=Mock(logits=torch.tensor([[1.0]])))
        language.config.id2label = {0: "en"}
        with (
            patch.multiple(
                config,
                TOXICITY_BACKEND=backend,
                DETOXIFY_BACKEND="openai",
                LOCAL_LLM_MODEL_DIR="fixture",
                DEVICE="cpu",
            ),
            patch.dict(os.environ, {"OPENAI_API_KEY": "offline"}),
            patch("logging.basicConfig"),
            patch("builtins.input", return_value="ok"),
            patch("openai.OpenAI") as client,
            patch.object(main.AutoTokenizer, "from_pretrained") as tokenizer,
            patch.object(main.AutoModelForCausalLM, "from_pretrained") as local,
            patch.object(
                main.AutoModelForSequenceClassification, "from_pretrained", return_value=language
            ),
            patch("sys.stdout", new_callable=io.StringIO) as out,
        ):
            clean = json.dumps(dict.fromkeys(LABELS, 0))
            client.return_value.chat.completions.create.return_value = response(clean)
            tokenizer.return_value.return_value = {}
            tokenizer.return_value.decode.side_effect = (
                lambda *a, **kw: tokenizer.return_value.call_args.args[0] + clean
            )
            local.return_value.to.return_value.generate.return_value = [[0]]
            with patch("torch.cuda.is_available", return_value=False):
                runpy.run_path(main.__file__, run_name="__main__")
            self.assertEqual(out.getvalue().strip(), "Comment: [en] ok")
            self.assertEqual(
                client.return_value.chat.completions.create.call_count, int(backend == "openai")
            )
            self.assertEqual(local.call_count, int(backend == "local_llm"))

    def test_remote_detection(self):
        self.run_detection("openai")

    def test_local_detection(self):
        self.run_detection("local_llm")

    def test_unknown_detector(self):
        with (
            patch.multiple(
                config,
                TOXICITY_BACKEND="invalid",
                DETOXIFY_BACKEND="local_llm",
                LOCAL_LLM_MODEL_DIR="fixture",
            ),
            patch("logging.basicConfig"),
            patch.object(main.AutoTokenizer, "from_pretrained"),
            patch.object(main.AutoModelForCausalLM, "from_pretrained"),
        ):
            with self.assertRaisesRegex(ValueError, "Unsupported TOXICITY_BACKEND"):
                runpy.run_path(main.__file__, run_name="__main__")


class DatasetTests(unittest.TestCase):
    def test_csv_order_does_not_change_label_order(self):
        import pandas as pd
        from dataset import CommentDataset

        rows = [{key: int(key == label) for key in reversed(LABELS)} for label in LABELS]
        frame = pd.DataFrame(rows)
        frame["comment_text"] = "sample"
        with patch.object(main.AutoTokenizer, "from_pretrained"):
            dataset = CommentDataset(frame)
        self.assertTrue(torch.equal(dataset.labels, torch.eye(6)))


class InferenceTests(unittest.TestCase):
    def test_batch_threshold_is_exclusive_and_preserves_probabilities(self):
        from utils.inference import classify_logits

        logits = torch.tensor([[-1.0, 0.0, 1.0], [2.0, 0.0, -2.0]])
        probabilities, labels = classify_logits(logits, 0.5)
        self.assertEqual(labels.tolist(), [[0, 0, 1], [1, 0, 0]])
        self.assertEqual(probabilities.tolist(), torch.sigmoid(logits).tolist())

    def test_local_llm_reuses_one_model_for_detection_and_rewrite(self):
        with (
            patch.object(main.AutoTokenizer, "from_pretrained"),
            patch.object(main.AutoModelForCausalLM, "from_pretrained") as load,
            patch("torch.cuda.is_available", return_value=False),
        ):
            backend = main.LocalLLMBackend(run_dir="", model_dir="fixture", max_new_tokens=4)
            detect = main.build_detector("local_llm", backend)
            clean = json.dumps(dict.fromkeys(LABELS, 0))
            backend._generate = Mock(side_effect=[clean, "revised", clean])
            self.assertFalse(detect("original").any())
            self.assertEqual(backend.detoxify("original").revised_comment, "revised")
            self.assertFalse(detect("revised").any())
            load.assert_called_once()
