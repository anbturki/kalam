import json

from kalam.adapters.workers_ai import API_BASE, Post, cloudflare_post
from kalam.config import ACCOUNT_ID_VAR, required_env
from kalam.ports.chat import ChatOutputError, ChatRequest, ChatTurn, ToolCall
from kalam.ports.llm import LlmRequest


class LlmEmptyResponseError(ChatOutputError):
    pass


class LlmTruncatedError(ChatOutputError):
    pass


class WorkersAiLlm:
    def __init__(self, post: Post = cloudflare_post, account_id: str | None = None) -> None:
        self.post = post
        self.account_id = account_id or required_env(ACCOUNT_ID_VAR)

    def complete(self, request: LlmRequest) -> str:
        url = f"{API_BASE}/{self.account_id}/ai/v1/chat/completions"
        messages = [{"role": "user", "content": request.prompt}]
        if request.system:
            messages.insert(0, {"role": "system", "content": request.system})
        body: dict = {
            "model": request.model,
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        if request.reasoning_effort:
            body["reasoning_effort"] = request.reasoning_effort
        choice = self.post(url, body)["choices"][0]
        text = (choice["message"].get("content") or "").strip()
        if text and choice.get("finish_reason") == "length":
            raise LlmTruncatedError(
                f"{request.model} stopped at the {request.max_tokens} token limit after {len(text)} characters"
            )
        if not text:
            raise LlmEmptyResponseError(
                f"{request.model} returned no text; its reasoning may have used all {request.max_tokens} tokens"
            )
        return text

    def chat(self, request: ChatRequest) -> ChatTurn:
        url = f"{API_BASE}/{self.account_id}/ai/v1/chat/completions"
        body: dict = {
            "model": request.model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        if request.tools:
            body["tools"] = [tool_payload(tool) for tool in request.tools]
        if request.reasoning_effort:
            body["reasoning_effort"] = request.reasoning_effort
        choice = self.post(url, body)["choices"][0]
        message = choice["message"]
        calls = tuple(call_of(raw) for raw in message.get("tool_calls") or [])
        text = (message.get("content") or "").strip()
        if not calls and not text:
            raise LlmEmptyResponseError(
                f"{request.model} returned no text; its reasoning may have used all {request.max_tokens} tokens"
            )
        if not calls and choice.get("finish_reason") == "length":
            raise LlmTruncatedError(
                f"{request.model} stopped at the {request.max_tokens} token limit after {len(text)} characters"
            )
        return ChatTurn(text=text, calls=calls)


def tool_payload(tool) -> dict:
    return {
        "type": "function",
        "function": {"name": tool.name, "description": tool.description, "parameters": tool.parameters},
    }


def call_of(raw: dict) -> ToolCall:
    function = raw["function"]
    arguments = function.get("arguments") or "{}"
    return ToolCall(
        id=raw["id"],
        name=function["name"],
        arguments=json.loads(arguments) if isinstance(arguments, str) else arguments,
    )
