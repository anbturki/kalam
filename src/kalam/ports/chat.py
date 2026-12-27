from dataclasses import dataclass
from typing import Protocol


class ChatOutputError(RuntimeError):
    pass


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass(frozen=True)
class ChatRequest:
    messages: list[dict]
    tools: tuple[ToolSpec, ...]
    model: str
    temperature: float
    max_tokens: int
    reasoning_effort: str | None = None


@dataclass(frozen=True)
class ChatTurn:
    text: str
    calls: tuple[ToolCall, ...]


class ChatClient(Protocol):
    def chat(self, request: ChatRequest) -> ChatTurn: ...
