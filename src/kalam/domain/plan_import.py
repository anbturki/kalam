import re
from dataclasses import dataclass, field

from kalam.domain.plan import Level, PlaylistKind, SourceStatus

BIDI_MARKS = re.compile("[\u200e\u200f\u2066-\u2069]")
ESCAPED = re.compile(r"\\([~*_|\[\]#>`-])")
BOLD = re.compile(r"\*\*(.+?)\*\*")
GROUP = re.compile(r"^(\d+)\.\s*(.+)$")
UMBRELLA = re.compile(r"umbrella playlist,\s*«(.+?)»", re.IGNORECASE)
SHORTS = re.compile(r"Shorts playlist,\s*«(.+?)»", re.IGNORECASE)
DROPPED = re.compile(r"^Dropped:\s*(.+?)(?:,\s*(which .+?))?\.?$", re.IGNORECASE)
LEVELS = {"B": Level.BASICS, "A": Level.ARCHITECT}

SECTION_SUMMARY = "recommendation"
SECTION_COURSES = "how the repeated courses merge"
SECTION_EPISODES = "episodes"
SECTION_RULES = "rules and next steps"


@dataclass
class ParsedEpisode:
    title: str
    level: Level
    problem: str
    short: str


@dataclass
class ParsedSource:
    course: str
    length: str
    lessons: str
    status: SourceStatus
    note: str = ""


@dataclass
class ParsedPlaylist:
    name: str
    kind: PlaylistKind = PlaylistKind.TOPIC
    summary: str = ""
    episodes: list[ParsedEpisode] = field(default_factory=list)
    sources: list[ParsedSource] = field(default_factory=list)


@dataclass
class ParsedPlan:
    title: str
    summary: str = ""
    playlists: list[ParsedPlaylist] = field(default_factory=list)
    loose_sources: list[ParsedSource] = field(default_factory=list)
    rules: list[tuple[str, str]] = field(default_factory=list)
    ignored: list[str] = field(default_factory=list)


class PlanDocumentError(ValueError):
    pass


def clean(text: str) -> str:
    text = BIDI_MARKS.sub("", text)
    text = BOLD.sub(r"\1", text)
    return ESCAPED.sub(r"\1", text).strip()


def is_table_line(line: str) -> bool:
    return line.lstrip().startswith("|")


def cells(line: str) -> list[str]:
    inner = line.strip().strip("|")
    return [clean(cell) for cell in re.split(r"(?<!\\)\|", inner)]


def table_rows(lines: list[str]) -> list[list[str]]:
    rows = [cells(line) for line in lines if is_table_line(line)]
    return [row for row in rows if row and not all(set(cell) <= {"-", " "} for cell in row)][1:]


def sections(markdown: str) -> list[tuple[int, str, list[str]]]:
    found: list[tuple[int, str, list[str]]] = []
    for line in markdown.splitlines():
        heading = re.match(r"^(#{1,3})\s+(.*)$", line)
        if heading:
            found.append((len(heading.group(1)), clean(heading.group(2)), []))
        elif found:
            found[-1][2].append(line)
    return found


def paragraphs(lines: list[str]) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    for line in lines:
        if is_table_line(line) or not line.strip():
            if current:
                blocks.append(" ".join(current))
                current = []
        else:
            current.append(line.strip())
    if current:
        blocks.append(" ".join(current))
    return [clean(block) for block in blocks]


def read_playlists(lines: list[str]) -> list[ParsedPlaylist]:
    playlists = []
    for row in table_rows(lines):
        if len(row) >= 6 and row[0].isdigit():
            playlists.append(ParsedPlaylist(row[1], summary=f"Biggest sources: {row[5]}" if row[5] else ""))
    return playlists


def read_extra_playlists(text: str) -> list[ParsedPlaylist]:
    extras = []
    for pattern, kind in ((UMBRELLA, PlaylistKind.UMBRELLA), (SHORTS, PlaylistKind.SHORTS)):
        match = pattern.search(clean(text))
        if match:
            extras.append(ParsedPlaylist(match.group(1), kind))
    return extras


def read_courses(lines: list[str], playlists: list[ParsedPlaylist]) -> list[ParsedSource]:
    loose: list[ParsedSource] = []
    target: ParsedPlaylist | None = None
    for row in table_rows(lines):
        name, length, lessons = (row + ["", "", ""])[:3]
        group = GROUP.match(name)
        if group and not lessons:
            index = int(group.group(1)) - 1
            target = playlists[index] if 0 <= index < len(playlists) else None
            continue
        status = SourceStatus.REPEAT if lessons.lower().startswith("repeats") else SourceStatus.USED
        note = lessons if status is SourceStatus.REPEAT else ""
        (target.sources if target else loose).append(ParsedSource(name, length, lessons, status, note))
    for paragraph in paragraphs(lines):
        dropped = DROPPED.match(paragraph)
        if dropped:
            loose.append(ParsedSource(dropped.group(1), "", "", SourceStatus.DROPPED, dropped.group(2) or ""))
    return loose


def read_episodes(parsed: ParsedPlan, sections_list: list[tuple[int, str, list[str]]]) -> None:
    by_name = {playlist.name: playlist for playlist in parsed.playlists}
    for level, heading, lines in sections_list:
        if level != 3:
            continue
        group = GROUP.match(heading)
        playlist = by_name.get(group.group(2) if group else heading)
        if playlist is None:
            raise PlanDocumentError(
                f"episodes listed under {heading!r}, which is not a playlist in the table"
            )
        for row in table_rows(lines):
            if len(row) >= 5 and row[0].isdigit():
                playlist.episodes.append(
                    ParsedEpisode(row[1], LEVELS.get(row[2], Level.BASICS), row[3], row[4])
                )


def parse_plan(markdown: str) -> ParsedPlan:
    found = sections(markdown)
    if not found or found[0][0] != 1:
        raise PlanDocumentError("the document must start with a title heading")
    parsed = ParsedPlan(title=found[0][1])
    for level, heading, lines in found[1:]:
        key = heading.lower()
        if level != 2:
            continue
        if key == SECTION_SUMMARY:
            body = paragraphs(lines)
            parsed.summary = "\n\n".join(body)
            parsed.playlists = read_playlists(lines)
            for extra in read_extra_playlists(" ".join(body)):
                parsed.playlists.append(extra)
        elif key == SECTION_COURSES:
            topic = [playlist for playlist in parsed.playlists if playlist.kind is PlaylistKind.TOPIC]
            parsed.loose_sources = read_courses(lines, topic)
        elif key == SECTION_RULES:
            parsed.rules = [(row[0], row[1]) for row in table_rows(lines) if len(row) >= 2]
        elif key != SECTION_EPISODES:
            parsed.ignored.append(heading)
    read_episodes(parsed, found)
    if not parsed.playlists:
        raise PlanDocumentError(
            "no playlists found: expected a table with a Playlist column under Recommendation"
        )
    return parsed
