import numpy as np

from kalam.adapters.workers_ai import QWEN_INSTRUCTION, WorkersAiBgeM3Embedder, WorkersAiQwenEmbedder


def test_documents_and_queries_use_the_right_fields_and_are_normalized():
    calls = []

    def post(url, body):
        calls.append((url, body))
        count = len(body.get("documents") or body.get("queries"))
        return {"result": {"data": [[3.0, 4.0, 0.0]] * count, "shape": [count, 3]}}

    embedder = WorkersAiQwenEmbedder(dim=2, post=post, account_id="acc")
    docs = embedder.embed_documents(["a", "b"])
    queries = embedder.embed_queries(["q"])

    assert calls[0][0].endswith("/accounts/acc/ai/run/@cf/qwen/qwen3-embedding-0.6b")
    assert calls[0][1] == {"documents": ["a", "b"]}
    assert calls[1][1] == {"queries": ["q"], "instruction": QWEN_INSTRUCTION}
    assert docs.shape == (2, 2)
    assert np.allclose(np.linalg.norm(queries, axis=1), 1.0)


def test_large_input_is_sent_in_batches():
    sizes = []

    def post(url, body):
        sizes.append(len(body["documents"]))
        return {"result": {"data": [[1.0, 0.0]] * sizes[-1]}}

    WorkersAiQwenEmbedder(post=post, account_id="acc").embed_documents(["x"] * 70)
    assert sizes == [32, 32, 6]


def test_missing_credentials_raise_a_named_config_error(monkeypatch):
    import pytest

    from kalam.config import ConfigError

    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    monkeypatch.setattr("kalam.config.load_dotenv", lambda *args, **kwargs: None)
    with pytest.raises(ConfigError, match="CLOUDFLARE_ACCOUNT_ID"):
        WorkersAiQwenEmbedder(post=lambda url, body: {})


def test_bge_m3_sends_text_for_documents_and_queries():
    calls = []

    def post(url, body):
        calls.append((url, body))
        return {"result": {"data": [[1.0, 0.0]] * len(body["text"])}}

    embedder = WorkersAiBgeM3Embedder(post=post, account_id="acc")
    embedder.embed_documents(["a"])
    embedder.embed_queries(["q"])

    assert calls[0][0].endswith("/accounts/acc/ai/run/@cf/baai/bge-m3")
    assert calls[0][1] == {"text": ["a"]}
    assert calls[1][1] == {"text": ["q"]}
    assert embedder.tag == "cf-bge-m3"
