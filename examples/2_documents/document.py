"""The document the agent works on, and the tools it uses to read and change it.

A tool is only as useful as what it lets the model see and do. Writing a report needs one tool; working
on it with someone needs the editing verbs a person would use: read it, change a sentence, cut a
section, move a section. Each tool below is one of those verbs, and each returns a short receipt so the
model knows what happened and the reader can follow along.

The page (web/index.html) shows this document. Every section carries a version number that goes up
when the section changes, so the page can flash only the part that changed.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import count


@dataclass
class Section:
    id: str
    heading: str
    markdown: str
    version: int = 1


title = ""
title_version = 0
sections: list[Section] = []
_ids = count(1)


def _find(heading: str) -> Section | None:
    wanted = heading.strip().lower()
    return next((s for s in sections if s.heading.lower() == wanted), None)


def _changed(section: Section) -> None:
    section.version += 1


def snapshot() -> dict:
    """What the page needs to draw the document."""
    return {"title": title, "title_version": title_version, "sections": [asdict(s) for s in sections]}


def as_markdown() -> str:
    body = "\n\n".join(f"## {s.heading}\n\n{s.markdown}" for s in sections)
    return f"# {title}\n\n{body}"


def clear() -> None:
    global title, title_version
    title, title_version = "", title_version + 1
    sections.clear()


# ---- the tools -------------------------------------------------------------------------------------
# Docstrings and type hints are what the model reads, so they say when to use each tool.


def read_document() -> str:
    """Read the whole document as it is now, with section headings. Call this before editing anything
    you did not write in this turn: the reader may have asked for changes since."""
    return as_markdown() if sections or title else "The document is empty."


def set_title(new_title: str) -> str:
    """Set the document's title."""
    global title, title_version
    title, title_version = new_title, title_version + 1
    return f"title is now {new_title!r}"


def write_section(heading: str, markdown: str, after: str = "") -> str:
    """Write a section's body in Markdown (tables allowed). If a section with this heading exists, its
    body is replaced; otherwise a new section is added at the end, or right after the section named in
    `after`. Write one section per call so the reader sees the document grow."""
    section = _find(heading)
    if section:
        section.markdown = markdown
        _changed(section)
        return f"replaced the body of {heading!r}"
    section = Section(f"s{next(_ids)}", heading, markdown)
    anchor = _find(after) if after else None
    sections.insert(sections.index(anchor) + 1 if anchor else len(sections), section)
    return f"added {heading!r}" + (f" after {after!r}" if anchor else " at the end")


def replace_text(heading: str, old: str, new: str) -> str:
    """Change one piece of text inside a section: `old` must appear in that section exactly as written.
    Use this for small edits (a sentence, a number, a phrase) so the rest of the section stays as is."""
    section = _find(heading)
    if not section:
        return f"no section called {heading!r}; sections are: {', '.join(s.heading for s in sections)}"
    if old not in section.markdown:
        return f"{old!r} is not in {heading!r}. Call read_document to see the exact text."
    section.markdown = section.markdown.replace(old, new, 1)
    _changed(section)
    return f"changed text in {heading!r}"


def rename_section(heading: str, new_heading: str) -> str:
    """Rename a section's heading."""
    section = _find(heading)
    if not section:
        return f"no section called {heading!r}"
    section.heading = new_heading
    _changed(section)
    return f"renamed {heading!r} to {new_heading!r}"


def remove_section(heading: str) -> str:
    """Delete a section and its body."""
    section = _find(heading)
    if not section:
        return f"no section called {heading!r}"
    sections.remove(section)
    return f"removed {heading!r}"


def move_section(heading: str, after: str = "") -> str:
    """Move a section so it sits right after the section named in `after`. Leave `after` empty to move
    it to the top."""
    section = _find(heading)
    if not section:
        return f"no section called {heading!r}"
    sections.remove(section)
    anchor = _find(after) if after else None
    if after and not anchor:
        sections.insert(0, section)
        return f"no section called {after!r}; moved {heading!r} to the top"
    sections.insert(sections.index(anchor) + 1 if anchor else 0, section)
    _changed(section)
    return f"moved {heading!r} " + (f"after {after!r}" if anchor else "to the top")


TOOLS = [read_document, set_title, write_section, replace_text, rename_section, remove_section, move_section]
