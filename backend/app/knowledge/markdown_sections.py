"""Tiny markdown helpers: heading tree, `- **Label:** value` bullets and pipe tables (R9)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_BULLET_RE = re.compile(r"^\s*-\s+\*\*(?P<label>[^*]+?):\*\*\s*(?P<value>.*)$")


@dataclass
class Section:
    title: str
    level: int
    body: str = ""  # text directly under the heading, before the first child heading
    raw: str = ""  # heading line + everything until the next heading of same/higher level
    children: list[Section] = field(default_factory=list)

    def walk(self) -> Iterator[Section]:
        yield self
        for child in self.children:
            yield from child.walk()

    def find(self, contains: str, level: int | None = None) -> Section | None:
        needle = contains.lower()
        for section in self.walk():
            if section is self:
                continue
            if needle in section.title.lower() and (level is None or section.level == level):
                return section
        return None


def normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_sections(text: str) -> Section:
    """Build a heading tree. Headings inside fenced code blocks are ignored."""
    lines = normalize_newlines(text).split("\n")
    headings: list[tuple[int, int, str]] = []  # (line_index, level, title)
    in_fence = False
    for i, line in enumerate(lines):
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = _HEADING_RE.match(line)
        if match:
            headings.append((i, len(match.group(1)), match.group(2).strip()))

    root = Section(title="", level=0, raw="\n".join(lines))
    first = headings[0][0] if headings else len(lines)
    root.body = "\n".join(lines[:first]).strip()
    stack: list[Section] = [root]
    for idx, (line_no, level, title) in enumerate(headings):
        next_heading = headings[idx + 1][0] if idx + 1 < len(headings) else len(lines)
        end = len(lines)
        for later_line, later_level, _ in headings[idx + 1 :]:
            if later_level <= level:
                end = later_line
                break
        section = Section(
            title=title,
            level=level,
            body="\n".join(lines[line_no + 1 : next_heading]).strip(),
            raw="\n".join(lines[line_no:end]).strip(),
        )
        while stack[-1].level >= level:
            stack.pop()
        stack[-1].children.append(section)
        stack.append(section)
    return root


def strip_code(value: str) -> str:
    return value.strip().strip("`").strip()


def extract_bullets(text: str) -> dict[str, str]:
    """Return {label: value} for lines like `- **Label:** value` (first occurrence wins)."""
    result: dict[str, str] = {}
    for line in normalize_newlines(text).split("\n"):
        match = _BULLET_RE.match(line)
        if match:
            label = match.group("label").strip()
            result.setdefault(label, strip_code(match.group("value")))
    return result


def parse_table(text: str) -> list[list[str]]:
    """Parse the first pipe table in `text` into rows of cells (header + separator skipped)."""
    rows: list[list[str]] = []
    seen_header = False
    for line in normalize_newlines(text).split("\n"):
        stripped = line.strip()
        if not stripped.startswith("|"):
            if rows or seen_header:
                break
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if not seen_header:
            seen_header = True
            continue
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows
