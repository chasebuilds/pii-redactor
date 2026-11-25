"""Replace findings with a mask or a consistent pseudonym, and keep a review row for each."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from pii_redactor.detect import KINDS, Finding, column_kind, find

TITLES = re.compile(r"^(?:mr|mrs|ms|mx|dr|prof)\.?\s+", re.IGNORECASE)


@dataclass
class ReviewRow:
    location: str
    kind: str
    found: str
    replacement: str
    rule: str
    confidence: str


@dataclass
class Redactor:
    """mode "mask" writes [EMAIL]; mode "pseudonym" writes [EMAIL_3], the same token every
    time the same value appears, across every cell, line and file this object sees."""

    mode: str = "mask"
    kinds: tuple[str, ...] = KINDS
    rows: list[ReviewRow] = field(default_factory=list)
    _tokens: dict[tuple[str, str], str] = field(default_factory=dict)
    _counts: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.mode not in ("mask", "pseudonym"):
            raise ValueError(f"mode must be mask or pseudonym, not {self.mode!r}")
        bad = [k for k in self.kinds if k not in KINDS]
        if bad:
            raise ValueError(f"unknown kinds: {', '.join(bad)} (known: {', '.join(KINDS)})")

    def token(self, kind: str, value: str) -> str:
        if self.mode == "mask":
            return f"[{kind}]"
        key = (kind, normalize(kind, value))
        if key not in self._tokens:
            self._counts[kind] = self._counts.get(kind, 0) + 1
            self._tokens[key] = f"[{kind}_{self._counts[kind]}]"
        return self._tokens[key]

    def text(self, text: str, location: str) -> str:
        """Redact free text."""
        return self._apply(text, find(text, self.kinds), location)

    def cell(self, value: str, header: str, location: str) -> str:
        """Redact one table cell. A column whose header names a kind (Email, DOB, Full name)
        is replaced whole; any other cell is scanned like free text."""
        kind = column_kind(header)
        if kind and kind in self.kinds and value.strip():
            f = Finding(kind, 0, len(value), value, f"column header '{header.strip()}'", "high")
            return self._apply(value, [f], location)
        return self.text(value, location)

    def _apply(self, text: str, found: list[Finding], location: str) -> str:
        out, pos = [], 0
        for f in found:
            rep = self.token(f.kind, f.text)
            out += [text[pos:f.start], rep]
            pos = f.end
            self.rows.append(ReviewRow(location, f.kind, f.text, rep, f.rule, f.confidence))
        out.append(text[pos:])
        return "".join(out)


def normalize(kind: str, value: str) -> str:
    v = " ".join(value.split()).lower()
    if kind == "NAME":
        return TITLES.sub("", v)
    if kind in ("PHONE", "SSN", "CARD"):
        digits = re.sub(r"\D", "", v)
        return digits[-10:] if kind == "PHONE" else digits
    return v
