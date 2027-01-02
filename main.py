import os
import json
import time
import torch
import logging
import getpass
import sys

from config import *
from utils.inference import classify_logits, model_directory
from openai import OpenAI
from transformers import AutoModelForCausalLM, AutoModelForSequenceClassification, AutoTokenizer

# -----------------
# OpenAI Agent
# -----------------
logger = logging.getLogger(__name__)


class Agent:
    """
    Agent for converting toxic comments to socially acceptable comments
    using OpenAI's LLM. If OpenAI API is unavailable, falls back gracefully.
    """

    def __init__(self, model: str = OPENAI_DETOX_MODEL, max_retries: int = 3):
        """
        Initialize the Agent.

        Args:
            model: Name of the OpenAI model to use.
            max_retries: Number of retries if request to OpenAI fails.
        """
        self.client: OpenAI | None = None
        self.model: str = model
        self.max_retries: int = max_retries
        self.logger = logging.getLogger(__name__)
        self._create_secure_openai_client()

    def _create_secure_openai_client(self):
        """
        Create a secure OpenAI client using the API key from environment variables.
        Logs warning if no key is found.
        """
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            self.logger.warning(
                "No OPENAI_API_KEY found. "
                "Set it using 'export OPENAI_API_KEY=your_key' (Linux/Mac) "
                "or 'setx OPENAI_API_KEY your_key' (Windows)."
            )
            return
        try:
            self.client = OpenAI(api_key=api_key)
            self.client.models.list()  # Test connection
            self.logger.info("OpenAI client created and tested successfully.")
        except Exception as e:
            self.logger.error(f"Failed to create OpenAI client: {e}")

    def detoxify(self, comment: str) -> LLMReply:
        """
        Convert a toxic comment to a socially acceptable version using OpenAI.
        Falls back to naive method if client unavailable.

        Args:
            comment: The input comment string.

        Returns:
            LLMReply object with revised comment and status.
        """
        if not self.client:
            self.logger.warning("No OpenAI client detected. Using naive fallback.")
            return LLMReply(
                success=False,
                has_meaning=False,
                error_message="No OpenAI client detected. Using naive fallback.",
                revised_comment=comment
            )

        if not isinstance(comment, str):
            raise TypeError(f"Expected comment as string, got {type(comment)}")

        # Define JSON schema for response validation
        schema = LLMReply.model_json_schema()
        schema["additionalProperties"] = False
        response_format_schema = {"name": "llm_reply", "schema": schema, "strict": True}

        # Retry loop in case OpenAI API call fails
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Convert hateful/toxic comments into socially acceptable comments "
                                "while preserving meaning."
                            )
                        },
                        {"role": "user", "content": comment}
                    ],
                    response_format={"type": "json_schema", "json_schema": response_format_schema}
                )

                try:
                    # Validate and return the response as LLMReply
                    return LLMReply.model_validate_json(response.choices[0].message.content)
                except Exception as e:
                    self.logger.error(f"Validation failed: {e}")
                    return LLMReply(success=False, has_meaning=False, error_message=str(e), revised_comment=comment)

            except Exception as e:
                self.logger.warning(f"Attempt {attempt + 1} failed: {e}")
                time.sleep(2 ** attempt)  # Exponential backoff
                if attempt == self.max_retries - 1:
                    self.logger.error("All retries failed. Using fallback.")
                    return LLMReply(success=False, has_meaning=False, error_message=str(e), revised_comment=comment)


def _predictions(reply: ToxicityReply):
    values = [getattr(reply, label) for label in TOXICITY_LABELS]
    return torch.tensor([values], dtype=torch.int64).cpu().numpy()


class DetectionError(RuntimeError):
    """The detector could not produce a trustworthy decision."""


class RewriteError(RuntimeError):
    """No verified rewrite was obtained within the configured budget."""


class OpenAIToxicityDetector:
    def __init__(self, model: str = OPENAI_DETECT_MODEL, max_retries: int = 3):
        self.client: OpenAI | None = None
        self.model: str = model
        self.max_retries: int = max_retries
        self.logger = logging.getLogger(__name__)
        self._create_secure_openai_client()

    def _create_secure_openai_client(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            self.logger.warning("No OPENAI_API_KEY found.")
            return
        try:
            self.client = OpenAI(api_key=api_key)
            self.client.models.list()
        except Exception as e:
            self.logger.error(f"Failed to create OpenAI client: {e}")

    def predict(self, comment: str):
        if not self.client:
            raise DetectionError("OpenAI client unavailable")

        schema = ToxicityReply.model_json_schema()
        schema["additionalProperties"] = False
        response_format_schema = {"name": "toxicity_reply", "schema": schema, "strict": True}

        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Classify the user text into 6 toxicity labels. "
                                "Return 0 or 1 for each label."
                            ),
                        },
                        {"role": "user", "content": comment},
                    ],
                    response_format={"type": "json_schema", "json_schema": response_format_schema},
                )
                parsed = ToxicityReply.model_validate_json(response.choices[0].message.content)
                return _predictions(parsed)
            except Exception as exc:
                self.logger.warning("Detection attempt %d failed (%s)", attempt + 1, type(exc).__name__)
                if attempt + 1 < self.max_retries:
                    time.sleep(2 ** attempt)
        raise DetectionError("OpenAI detection attempts exhausted")


class LocalLLMBackend:
    def __init__(self, *, run_dir: str, model_dir: str, max_new_tokens: int):
        self.run_dir = run_dir
        self.model_dir = model_dir
        self.max_new_tokens = max_new_tokens
        self.logger = logging.getLogger(__name__)

        if not self.model_dir and self.run_dir:
            self.model_dir = model_directory(self.run_dir)

        tokenizer_dir = self.run_dir or self.model_dir
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_dir, cache_dir=LLM_TOKENIZER_CACHE)

        if torch.cuda.is_available():
            self.model = AutoModelForCausalLM.from_pretrained(self.model_dir, device_map="auto", cache_dir=LLM_MODEL_CACHE)
        else:
            self.model = AutoModelForCausalLM.from_pretrained(self.model_dir, cache_dir=LLM_MODEL_CACHE).to(DEVICE)
        self.model.eval()

    def _generate(self, prompt: str) -> str:
        inputs = self.tokenizer(prompt, return_tensors="pt")
        if hasattr(self.model, "device"):
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
        else:
            inputs = {k: v.to(DEVICE) for k, v in inputs.items()}

        with torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=self.max_new_tokens,
                do_sample=False,
            )
        text = self.tokenizer.decode(out[0], skip_special_tokens=True)
        return text[len(prompt):].strip()

    @staticmethod
    def _extract_json(text: str) -> dict:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("No JSON object found")
        return json.loads(text[start : end + 1])

    def predict_toxicity(self, comment: str):
        prompt = (
            "Return strict JSON with keys: toxic, severe_toxic, obscene, threat, insult, identity_hate. "
            "Each value must be 0 or 1.\n\n"
            f"Text:\n{comment}\n\nJSON:\n"
        )
        try:
            data = self._extract_json(self._generate(prompt))
            parsed = ToxicityReply.model_validate(data)
            return _predictions(parsed)
        except Exception as exc:
            raise DetectionError("Local model did not return valid labels") from exc

    def detoxify(self, comment: str) -> LLMReply:
        prompt = (
            "Rewrite the following text to be socially acceptable while preserving meaning. "
            "Return only the rewritten text.\n\n"
            f"Text:\n{comment}\n\nRewritten:\n"
        )
        revised = self._generate(prompt)
        return LLMReply(success=True, has_meaning=True, error_message="", revised_comment=revised or comment)


def build_detector(backend: str, local_llm: LocalLLMBackend | None):
    """Choose a prediction callable once, before the rewrite loop."""
    if backend == "openai":
        return OpenAIToxicityDetector().predict
    if backend == "local_llm":
        if local_llm is None:
            raise ValueError("Local LLM backend was not initialized")
        return local_llm.predict_toxicity
    if backend != "classifier":
        raise ValueError(f"Unsupported TOXICITY_BACKEND: {TOXICITY_BACKEND}")

    if os.path.exists(MODEL_PATH):
        tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
        model = AutoModelForSequenceClassification.from_pretrained(model_directory(MODEL_PATH))
    else:
        tokenizer = AutoTokenizer.from_pretrained(TOKENIZER, cache_dir=TOXIC_TOKENIZER_CACHE)
        model = AutoModelForSequenceClassification.from_pretrained(
            MODEL,
            num_labels=len(TOXICITY_LABELS),
            problem_type="multi_label_classification",
            cache_dir=TOXIC_MODEL_CACHE,
        )
    model.to(DEVICE)
    model.eval()

    @torch.no_grad()
    def predict(comment: str):
        inputs = tokenizer(comment, truncation=True, padding="max_length", return_tensors="pt")
        outputs = model(
            input_ids=inputs["input_ids"].to(DEVICE),
            attention_mask=inputs["attention_mask"].to(DEVICE),
        )
        if not torch.isfinite(outputs.logits).all():
            raise DetectionError("Classifier returned non-finite scores")
        return classify_logits(outputs.logits, THRESHOLD)[1]

    return predict


def _is_clean(text, detect) -> bool:
    try:
        labels = detect(text)
    except DetectionError:
        raise
    except Exception as exc:
        raise DetectionError("Detector unavailable") from exc
    if getattr(labels, "shape", None) != (1, len(TOXICITY_LABELS)):
        raise DetectionError("Invalid detector output")
    return not labels.any()


def detoxify_comment(comment, detect, rewrite, *, max_rewrites=MAX_REWRITES) -> LLMReply:
    """Return only text that passed detection. Every rewrite consumes one attempt."""
    if _is_clean(comment, detect):
        return LLMReply(success=True, has_meaning=True, error_message="", revised_comment=comment)

    for _ in range(max_rewrites):
        try:
            reply = rewrite(comment)
        except Exception as exc:
            raise RewriteError("Rewrite failed") from exc
        if not reply.success:
            continue
        comment = reply.revised_comment
        if _is_clean(comment, detect):
            return reply
    raise RewriteError("Rewrite limit reached without a verified result")


# -----------------
# Main
# -----------------
if __name__ == "__main__":

    # -----------------
    # Logger setup
    # -----------------
    logging.basicConfig(
        filename='app.log',
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    toxicity_backend = str(TOXICITY_BACKEND).lower()
    detoxify_backend = str(DETOXIFY_BACKEND).lower()

    needs_openai = toxicity_backend == "openai" or detoxify_backend == "openai"
    if needs_openai and not os.environ.get("OPENAI_API_KEY"):
        api_key = getpass.getpass("Enter your OpenAI API key (will not be shown as you type): ")
        os.environ["OPENAI_API_KEY"] = api_key

    local_llm = None
    if toxicity_backend == "local_llm" or detoxify_backend == "local_llm":
        if not LOCAL_LLM_RUN_DIR and not LOCAL_LLM_MODEL_DIR:
            raise ValueError("LOCAL_LLM_RUN_DIR or LOCAL_LLM_MODEL_DIR must be set for local_llm backend")
        local_llm = LocalLLMBackend(
            run_dir=LOCAL_LLM_RUN_DIR,
            model_dir=LOCAL_LLM_MODEL_DIR,
            max_new_tokens=LOCAL_LLM_MAX_NEW_TOKENS,
        )

    detect = build_detector(toxicity_backend, local_llm)

    detoxifier = None
    if detoxify_backend == "openai":
        detoxifier = Agent()
    elif detoxify_backend == "local_llm":
        detoxifier = local_llm
    else:
        raise ValueError(f"Unsupported DETOXIFY_BACKEND: {DETOXIFY_BACKEND}")

    # Prompt user for input comment
    comment: str = input("Please input the comment: ")

    # -------------------
    # Language Detection
    # -------------------
    detector_tokenizer = AutoTokenizer.from_pretrained(DETECTOR, cache_dir=ROBERTA_TOKENIZER_CACHE)
    detector = AutoModelForSequenceClassification.from_pretrained(DETECTOR, cache_dir=ROBERTA_CACHE)

    inputs = detector_tokenizer(comment, padding=True, truncation=True, return_tensors="pt")

    with torch.no_grad():
        logits = detector(**inputs).logits

    preds = torch.softmax(logits, dim=-1)
    
    # Map raw predictions to languages
    id2lang = detector.config.id2label
    vals, idxs = torch.max(preds, dim=1)
    language_score = {id2lang[k.item()]: v.item() for k, v in zip(idxs, vals)}
    comment = f'[{list(language_score.keys())[0]}] ' + comment
    
    try:
        result = detoxify_comment(comment, detect, detoxifier.detoxify)
    except DetectionError as exc:
        print(f"Detection failed: {exc}", file=sys.stderr)
        sys.exit(1)
    except RewriteError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)

    if result.has_meaning:
        print(f"Comment: {result.revised_comment}")
    else:
        print("This comment doesn't contain any meaningful content.")
