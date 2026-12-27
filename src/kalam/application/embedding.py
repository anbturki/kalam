from kalam.application.progress import OnProgress, ignore_progress
from kalam.ports.embedder import Embedder
from kalam.ports.vectors import VectorStore

SAVE_EVERY = 256


def embed_pending(vectors: VectorStore, embedder: Embedder, on_progress: OnProgress = ignore_progress) -> int:
    chunks = vectors.pending(embedder.tag)
    on_progress(0, len(chunks))
    for start in range(0, len(chunks), SAVE_EVERY):
        batch = chunks[start : start + SAVE_EVERY]
        matrix = embedder.embed_documents([chunk.text for chunk in batch])
        vectors.save(embedder.tag, [chunk.id for chunk in batch], matrix)
        on_progress(start + len(batch), len(chunks))
    return len(chunks)
