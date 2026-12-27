from typing import Protocol

import numpy as np


class Embedder(Protocol):
    @property
    def tag(self) -> str: ...

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...

    def embed_queries(self, texts: list[str]) -> np.ndarray: ...
