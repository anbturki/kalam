from kalam.adapters.embedders import EmbedModel
from kalam.adapters.workers_ai import WorkersAiBgeM3Embedder, WorkersAiEmbedder, WorkersAiQwenEmbedder
from kalam.config import embed_model
from kalam.ports.embedder import Embedder

WORKERS_AI_EMBEDDERS: dict[EmbedModel, type[WorkersAiEmbedder]] = {
    EmbedModel.QWEN3_0_6B: WorkersAiQwenEmbedder,
    EmbedModel.BGE_M3: WorkersAiBgeM3Embedder,
}


def make_embedder(model: EmbedModel | None, dim: int | None) -> Embedder:
    return WORKERS_AI_EMBEDDERS[model or embed_model()](dim)
