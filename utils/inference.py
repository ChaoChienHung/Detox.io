"""Shared classifier conventions for interactive use and batch evaluation."""
import os

import torch


def model_directory(root: str) -> str:
    """A training run keeps its tokenizer at the root and weights in model/."""
    nested = os.path.join(root, "model")
    return nested if os.path.isdir(root) and os.path.exists(nested) else root


def classify_logits(logits, threshold: float):
    probabilities = torch.sigmoid(logits).cpu().numpy()
    return probabilities, (probabilities > threshold).astype(int)
