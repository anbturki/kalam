from enum import StrEnum

import numpy as np


class EmbedModel(StrEnum):
    QWEN3_0_6B = "qwen3-0.6b"
    BGE_M3 = "bge-m3"


def truncate_and_normalize(vectors: np.ndarray, dim: int | None) -> np.ndarray:
    cut = vectors[:, :dim] if dim else vectors
    return cut / np.linalg.norm(cut, axis=1, keepdims=True)
