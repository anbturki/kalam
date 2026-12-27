from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class LlmRequest:
    system: str
    prompt: str
    model: str
    temperature: float
    max_tokens: int
    reasoning_effort: str | None = None


class LlmClient(Protocol):
    def complete(self, request: LlmRequest) -> str: ...
