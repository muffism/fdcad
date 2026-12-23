"""Plain words for topological names in messages (DECISIONS D2941).

A message is made where a feature fails and may hold the stored name of a face, edge
or vertex, such as ``edge(f6/side/e10|f8/side/e3#2)``. The name is for the file and
for finding the item again; the user knows "edge of Extrude 1 and Cut 1". The
messages keep the names, which code reads, and are put into words when they are shown.
"""

from __future__ import annotations

import re
from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fdcad.core.document.model import Document
    from fdcad.core.features.base import FeatureResult

_START = re.compile(r"(?<![\w/])(?:(edge|vertex)\(|(f\d+)/)")
_OWNER = re.compile(r"f\d+(?=/)")
#: What may stand between two names of one list.
_BETWEEN = re.compile(r"(?:, and |, | and )(?=(?:(?:edge|vertex)\(|f\d+/))")
_KIND_BEFORE = re.compile(r"\b(faces?|edges?|vertex|vertices)\s+$", re.IGNORECASE)
_PLURAL = {"face": "faces", "edge": "edges", "vertex": "vertices"}
_ARTICLE = {"face": "a face", "edge": "an edge", "vertex": "a vertex"}


def _end_of(text: str, start: int) -> int:
    """Where the name that starts at ``start`` ends: brackets inside it belong to it."""
    depth = 0
    i = start
    while i < len(text):
        char = text[i]
        if char == "(":
            depth += 1
        elif char == ")":
            if depth == 0:
                break
            depth -= 1
        elif char.isspace() or (depth == 0 and char in ",;:'\""):
            break
        i += 1
    while i > start and text[i - 1] in ".:?!":
        i -= 1
    return i


def name_parts(name: str) -> list[str]:
    """The face names inside an edge or vertex name; a face name gives itself."""
    if not name.startswith(("edge(", "vertex(")):
        return [name]
    out, depth, part = [], 0, ""
    for char in name[name.index("(") + 1 : -1]:
        if char == "|" and depth == 0:
            out.append(part)
            part = ""
            continue
        depth += (char == "(") - (char == ")")
        part += char
    return [*out, part]


def owners(name: str) -> list[str]:
    """Ids of the features that made the item: one for a face, one for each face beside
    an edge or a vertex. Features that only appear inside a face's name are left out."""
    out: list[str] = []
    for part in name_parts(name):
        found = _OWNER.match(part)
        if found is not None and found.group() not in out:
            out.append(found.group())
    return out


def owner_text(ids: list[str], doc: Document | None) -> str:
    """The names of the features ``ids`` in tree order: "Extrude 1 and Cut 1"."""
    order = {f.id: (i, f.name) for i, f in enumerate(doc.features)} if doc is not None else {}
    names = [order[i][1] for i in sorted((i for i in ids if i in order), key=lambda i: order[i][0])]
    if len(names) < len(ids) or not names:
        names.append("a feature that is not in the part")
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _kind(name: str) -> str:
    return "edge" if name.startswith("edge(") else "vertex" if name[:7] == "vertex(" else "face"


def plain_names(names: list[str], doc: Document | None) -> str:
    """The items ``names`` in words: "a face of Extrude 1", "faces of Extrude 1"."""
    ids = list(dict.fromkeys(i for n in names for i in owners(n)))
    kind = _kind(names[0]) if names else "face"
    lead = _ARTICLE[kind] if len(names) == 1 else _PLURAL[kind]
    return f"{lead} of {owner_text(ids, doc)}" if ids else lead


def plain_text(text: str, doc: Document | None) -> str:
    """``text`` with every topological name in it put into words."""
    out, at = "", 0
    while (found := _START.search(text, at)) is not None:
        out += text[at : found.start()]
        names: list[str] = []
        start = found.start()
        while True:
            end = _end_of(text, start)
            names.append(text[start:end])
            more = _BETWEEN.match(text, end)
            if more is None:
                break
            start = more.end()
        ids = list(dict.fromkeys(i for n in names for i in owners(n)))
        at = max(end, found.end())
        if not ids:  # no stored name after all
            out += text[found.start() : at]
        elif (before := _KIND_BEFORE.search(out)) is not None:
            out = out[: before.end(1)] + f" of {owner_text(ids, doc)}"
        else:
            lead = "to " if out.endswith("missing reference ") else ""
            out += lead + plain_names(names, doc)
    return out + text[at:]


def plain_issues(results: dict[str, FeatureResult], doc: Document) -> None:
    """Put the messages of a finished rebuild into words, for every place that shows
    them. The rebuild's own stored results are left as they are."""
    for fid, result in results.items():
        issues = [replace(i, message=plain_text(i.message, doc)) for i in result.issues]
        if issues != result.issues:
            results[fid] = replace(result, issues=issues)
