import json
import urllib.request
from collections.abc import Callable
from typing import ClassVar

import numpy as np

from kalam.adapters.embedders import truncate_and_normalize
from kalam.config import ACCOUNT_ID_VAR, API_TOKEN_VAR, required_env

API_BASE = "https://api.cloudflare.com/client/v4/accounts"
QWEN_INSTRUCTION = "Given a search query, retrieve the transcript passage that answers it"
BATCH_SIZE = 32
TIMEOUT_SECONDS = 300

Post = Callable[[str, dict], dict]


def cloudflare_post(url: str, body: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {required_env(API_TOKEN_VAR)}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


class WorkersAiEmbedder:
    model: str
    tag_prefix: str
    document_field: str
    query_field: str
    query_extras: ClassVar[dict[str, str]]

    def __init__(
        self, dim: int | None = None, post: Post = cloudflare_post, account_id: str | None = None
    ) -> None:
        self.dim = dim
        self.tag = f"{self.tag_prefix}-{dim}" if dim else self.tag_prefix
        self.post = post
        self.account_id = account_id or required_env(ACCOUNT_ID_VAR)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return self._run(texts, self.document_field, {})

    def embed_queries(self, texts: list[str]) -> np.ndarray:
        return self._run(texts, self.query_field, self.query_extras)

    def _run(self, texts: list[str], field: str, extras: dict[str, str]) -> np.ndarray:
        url = f"{API_BASE}/{self.account_id}/ai/run/{self.model}"
        batches = []
        for start in range(0, len(texts), BATCH_SIZE):
            body = {field: texts[start : start + BATCH_SIZE], **extras}
            batches.append(np.array(self.post(url, body)["result"]["data"], dtype=np.float32))
        return truncate_and_normalize(np.concatenate(batches), self.dim)


class WorkersAiQwenEmbedder(WorkersAiEmbedder):
    model = "@cf/qwen/qwen3-embedding-0.6b"
    tag_prefix = "cf-qwen3-0.6b"
    document_field = "documents"
    query_field = "queries"
    query_extras: ClassVar[dict[str, str]] = {"instruction": QWEN_INSTRUCTION}


class WorkersAiBgeM3Embedder(WorkersAiEmbedder):
    model = "@cf/baai/bge-m3"
    tag_prefix = "cf-bge-m3"
    document_field = "text"
    query_field = "text"
    query_extras: ClassVar[dict[str, str]] = {}
