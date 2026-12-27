from kalam.application.events import EventKind
from kalam.application.tools import Tool, ToolResult
from kalam.application.translate import MAX_ROUNDS, TranslateConfig, load_translate_config, translate
from kalam.config import RESOURCES
from kalam.domain.workflow import Destination, GlossaryEntry, Replacement
from kalam.ports.chat import ChatOutputError, ChatTurn, ToolCall, ToolSpec

RLM = "\u200f"
WORKFLOWS = RESOURCES / "content"


class ScriptedChat:
    def __init__(self, turns: list[ChatTurn]) -> None:
        self.turns = turns
        self.requests = []

    def chat(self, request):
        self.requests.append(request)
        return self.turns[len(self.requests) - 1]


def lookup_tool(seen: list[dict]) -> Tool:
    def run(arguments: dict) -> ToolResult:
        seen.append(arguments)
        return ToolResult([{"text": "داتا سنتر"}], "1 passages")

    return Tool(ToolSpec("search_transcripts", "d", {"type": "object"}), run)


CONFIG = TranslateConfig(
    system="style",
    glossary=(GlossaryEntry("on-premises", "على سيرفرات الشركة", "not a website", ("on-prem",)),),
    spelling=(Replacement("علشان", "عشان"),),
)


def run(chat, tools=None, destination=Destination.TELEPROMPTER):
    events = []
    result = translate(
        "Run it on-prem",
        destination,
        chat,
        tools or [],
        CONFIG,
        "m",
        lambda kind, fields: events.append((kind, fields)),
    )
    return result, events


def test_a_tool_call_is_run_and_its_result_goes_back_to_the_model():
    seen: list[dict] = []
    chat = ScriptedChat(
        [
            ChatTurn("", (ToolCall("c1", "search_transcripts", {"query": "data center"}),)),
            ChatTurn("علشان كده / تمام", ()),
        ]
    )

    result, events = run(chat, [lookup_tool(seen)])

    assert seen == [{"query": "data center"}]
    assert result == "عشان كده / تمام"
    tool_message = chat.requests[1].messages[-1]
    assert tool_message["role"] == "tool" and tool_message["tool_call_id"] == "c1"
    assert chat.requests[1].messages[-2]["tool_calls"][0]["function"]["name"] == "search_transcripts"
    assert [kind for kind, _ in events] == [EventKind.TOOL, EventKind.RESULT]
    assert events[0][1]["summary"] == "1 passages"


def test_the_glossary_is_put_in_the_prompt_by_code_when_the_term_appears():
    chat = ScriptedChat([ChatTurn("x", ())])

    run(chat)

    prompt = chat.requests[0].messages[1]["content"]
    assert "on-premises -> على سيرفرات الشركة (not a website)" in prompt


def test_an_unknown_tool_is_reported_to_the_model_not_raised():
    chat = ScriptedChat([ChatTurn("", (ToolCall("c1", "nope", {}),)), ChatTurn("done", ())])

    result, events = run(chat)

    assert result == "done"
    assert "unknown tool" in events[0][1]["summary"]


def test_after_the_last_round_the_model_is_asked_for_text_without_tools():
    loop = [
        ChatTurn("", (ToolCall(f"c{i}", "search_transcripts", {"query": "q"}),)) for i in range(MAX_ROUNDS)
    ]
    chat = ScriptedChat([*loop, ChatTurn("final", ())])

    result, _ = run(chat, [lookup_tool([])])

    assert result == "final"
    assert chat.requests[-1].tools == ()


def test_direction_marks_follow_the_destination():
    chat = ScriptedChat([ChatTurn("نص", ())])

    result, _ = run(chat, destination=Destination.CHAT)

    assert result == RLM + "نص"


def test_the_shipped_config_loads_prompts_glossary_and_spelling():
    config = load_translate_config(WORKFLOWS)

    assert "Approved example" in config.system and "## Tools" in config.system
    assert len(config.glossary) > 10
    assert any(rule.old == "علشان" for rule in config.spelling)


def test_a_reply_with_no_text_is_retried_once_with_more_room():
    class Flaky:
        def __init__(self) -> None:
            self.efforts = []

        def chat(self, request):
            self.efforts.append(request.max_tokens)
            if len(self.efforts) == 1:
                raise ChatOutputError("no text")
            return ChatTurn("تمام", ())

    chat = Flaky()

    result, _ = run(chat)

    assert result == "تمام"
    assert chat.efforts[1] == chat.efforts[0] * 2
