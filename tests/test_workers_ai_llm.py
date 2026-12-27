import pytest

from kalam.adapters.workers_ai_llm import LlmTruncatedError, WorkersAiLlm
from kalam.ports.llm import LlmRequest


def reply(content: str, finish_reason: str):
    return lambda url, body: {"choices": [{"message": {"content": content}, "finish_reason": finish_reason}]}


def request() -> LlmRequest:
    return LlmRequest(system="", prompt="p", model="m", temperature=0.0, max_tokens=50, reasoning_effort=None)


def test_a_complete_answer_is_returned():
    assert WorkersAiLlm(reply(" hello ", "stop"), "acct").complete(request()) == "hello"


def test_an_answer_cut_off_by_the_token_limit_is_an_error_not_silent_text():
    with pytest.raises(LlmTruncatedError):
        WorkersAiLlm(reply("half an ans", "length"), "acct").complete(request())
