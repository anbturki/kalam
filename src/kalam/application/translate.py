import json
from dataclasses import dataclass, replace
from pathlib import Path

from kalam.application.events import Emit, EventKind
from kalam.application.tools import Tool
from kalam.application.workflow_engine import glossary_lines, matching_entries, replace_whole
from kalam.domain.workflow import (
    Destination,
    GlossaryEntry,
    Replacement,
    apply_direction,
    parse_glossary_entry,
    parse_replacement,
)
from kalam.ports.chat import ChatClient, ChatOutputError, ChatRequest, ChatTurn, ToolCall

MAX_ROUNDS = 6
MAX_TOOL_CHARS = 6000
TEMPERATURE = 0.0
MAX_TOKENS = 8000
REASONING_EFFORT = "low"
RETRY_EFFORT = "low"
RETRY_TOKEN_FACTOR = 2
PROMPT_FILES = ("prompts/rules.md", "prompts/examples.md")
GLOSSARY_FILE = "data/glossary.json"
SPELLING_FILE = "data/spelling.json"
FINISH_NOW = "Write the final Arabic now, without using any more tools."


@dataclass(frozen=True)
class TranslateConfig:
    system: str
    glossary: tuple[GlossaryEntry, ...]
    spelling: tuple[Replacement, ...]


def load_translate_config(directory: Path) -> TranslateConfig:
    system = "\n\n".join((directory / name).read_text(encoding="utf-8").strip() for name in PROMPT_FILES)
    glossary = json.loads((directory / GLOSSARY_FILE).read_text(encoding="utf-8"))
    spelling = json.loads((directory / SPELLING_FILE).read_text(encoding="utf-8"))
    return TranslateConfig(
        system=system,
        glossary=tuple(parse_glossary_entry(entry) for entry in glossary),
        spelling=tuple(parse_replacement(rule) for rule in spelling),
    )


def translate(
    english: str,
    destination: Destination,
    chat: ChatClient,
    tools: list[Tool],
    config: TranslateConfig,
    model: str,
    emit: Emit,
) -> str:
    by_name = {tool.spec.name: tool for tool in tools}
    fixed = glossary_lines(matching_entries(english, config.glossary))
    messages: list[dict] = [
        {"role": "system", "content": config.system},
        {"role": "user", "content": user_prompt(english, fixed)},
    ]
    text = ""
    for round_number in range(MAX_ROUNDS + 1):
        offered = tuple(tool.spec for tool in tools) if round_number < MAX_ROUNDS else ()
        turn = ask(chat, ChatRequest(messages, offered, model, TEMPERATURE, MAX_TOKENS, REASONING_EFFORT))
        if not turn.calls:
            text = turn.text
            break
        messages.append(assistant_message(turn.text, turn.calls))
        for call in turn.calls:
            messages.append(run_tool(call, by_name, emit))
    cleaned = spell(text, config.spelling)
    final = apply_direction(cleaned, destination)
    emit(EventKind.RESULT, {"workflow": "translate", "result": final})
    return final


def ask(chat: ChatClient, request: ChatRequest) -> ChatTurn:
    try:
        return chat.chat(request)
    except ChatOutputError:
        return chat.chat(
            replace(
                request, reasoning_effort=RETRY_EFFORT, max_tokens=request.max_tokens * RETRY_TOKEN_FACTOR
            )
        )


def user_prompt(english: str, fixed: str) -> str:
    return (
        f"English:\n{english}\n\nFixed translations (use exactly; they win over everything else):\n{fixed}\n\n"
        "Look up the words you are unsure about with the tools first, then write the spoken Egyptian version "
        "in the approved style. Return only the Arabic, phrases separated by ' / '."
    )


def assistant_message(text: str, calls: tuple[ToolCall, ...]) -> dict:
    return {
        "role": "assistant",
        "content": text,
        "tool_calls": [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.name, "arguments": json.dumps(call.arguments, ensure_ascii=False)},
            }
            for call in calls
        ],
    }


def run_tool(call: ToolCall, by_name: dict[str, Tool], emit: Emit) -> dict:
    tool = by_name.get(call.name)
    try:
        if tool is None:
            raise KeyError(f"unknown tool {call.name}")
        result = tool.run(call.arguments)
        content, summary = result.content, result.summary
    except (KeyError, ValueError, TypeError) as error:
        content, summary = {"error": str(error)}, f"failed: {error}"
    emit(EventKind.TOOL, {"name": call.name, "arguments": call.arguments, "summary": summary})
    body = json.dumps(content, ensure_ascii=False)[:MAX_TOOL_CHARS]
    return {"role": "tool", "tool_call_id": call.id, "content": body}


def spell(text: str, rules: tuple[Replacement, ...]) -> str:
    for rule in rules:
        text, _ = replace_whole(text, rule.old, rule.new)
    return text
