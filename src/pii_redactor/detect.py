"""Find personal information in a string. Rules only: regular expressions, checksums,
keyword context and a short first-name list. No model, no network.

Each finding has a kind, a character span, the rule that fired and a confidence:
"high" for a pattern with a checksum or a labelled field, "medium" for a pattern alone.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from importlib import resources

KINDS = ("NAME", "EMAIL", "PHONE", "SSN", "CARD", "ADDRESS", "DOB")


@dataclass(frozen=True)
class Finding:
    kind: str
    start: int
    end: int
    text: str
    rule: str
    confidence: str  # "high" or "medium"


def _load_names() -> frozenset[str]:
    data = resources.files("pii_redactor").joinpath("data/first_names.txt").read_text("utf-8")
    return frozenset(w.strip().lower() for w in data.split() if w.strip())


FIRST_NAMES = _load_names()

EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")

PHONE = re.compile(
    r"(?<![\w-])(?:\+?1[\s.-]?)?(?:\(\d{3}\)\s?|\d{3}[\s.-])\d{3}[\s.-]\d{4}(?:\s?(?:x|ext\.?)\s?\d{1,5})?(?![\w-])"
)
SSN = re.compile(r"(?<![\w-])(\d{3})[- ](\d{2})[- ](\d{4})(?![\w-])")
SSN_LABELLED = re.compile(r"\b(?:SSN|social security(?: number| no\.?)?)\s*[:#]?\s*(\d{9}|\d{3}[- ]\d{2}[- ]\d{4})\b",
                          re.IGNORECASE)
CARD = re.compile(r"(?<![\w-])(?:\d[ -]?){12,18}\d(?![\w-])")

DATE = (r"(?:\d{1,2}[/-]\d{1,2}[/-](?:\d{4}|\d{2})|\d{4}-\d{2}-\d{2}|"
        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.? \d{1,2},? \d{4}|"
        r"\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]* \d{4})")
DOB = re.compile(r"\b(?:DOB|D\.O\.B\.|date of birth|birth ?date|born(?: on)?|birthday)\s*[:\-]?\s*(" + DATE + ")",
                 re.IGNORECASE)

SUFFIX = (r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct|Way|Place|Pl|"
          r"Terrace|Ter|Circle|Cir|Parkway|Pkwy|Highway|Hwy|Trail|Trl)")
ADDRESS = re.compile(
    r"\b\d{1,6}\s+(?:[NSEW]\.?\s+)?(?:[A-Z][a-z]+\.?\s+){1,3}" + SUFFIX + r"\b\.?"
    r"(?:,?\s+(?:Apt|Apartment|Unit|Suite|Ste|#)\.?\s*[\w-]+)?"
    r"(?:,\s*[A-Z][a-z]+(?:\s[A-Z][a-z]+)*,?\s+[A-Z]{2}(?:\s+\d{5}(?:-\d{4})?)?)?"
)

TITLE_NAME = re.compile(r"\b(?:Mr|Mrs|Ms|Mx|Dr|Prof)\.?\s+((?:[A-Z][a-z'-]+\s?){1,3})")
LABEL_NAME = re.compile(r"\b(?i:name|patient|customer|client|contact|employee|tenant|applicant)\s*:\s*"
                        r"((?:[A-Z][a-z'-]+)(?:\s+[A-Z]\.)?(?:\s+[A-Z][a-z'-]+){1,2})")
CAP_WORD = re.compile(r"\b[A-Z][a-z'-]+\b")
SURNAME_AFTER = re.compile(r"(?:\s+[A-Z]\.)?\s+(?:Mc|Mac|O')?[A-Z][a-z'-]+\b")


# Words just before a 3-2-4 number that mark it as a product or document code, not an SSN.
NOT_SSN_BEFORE = re.compile(
    r"(?i)\b(?:part|model|item|sku|serial|order|invoice|ref|lot|batch)\b\.?\s*(?:no\.?|number|#)?\s*$"
)


def luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


def ssn_shape_ok(area: str, group: str, serial: str) -> bool:
    return area not in ("000", "666") and group != "00" and serial != "0000"


def find(text: str, kinds: tuple[str, ...] = KINDS) -> list[Finding]:
    """All findings in text, overlaps resolved (high confidence first, then the longer span)."""
    out: list[Finding] = []

    def add(kind: str, start: int, end: int, rule: str, conf: str) -> None:
        if kind in kinds:
            out.append(Finding(kind, start, end, text[start:end], rule, conf))

    for m in EMAIL.finditer(text):
        add("EMAIL", m.start(), m.end(), "email pattern", "high")
    for m in SSN_LABELLED.finditer(text):
        digits = re.sub(r"\D", "", m.group(1))
        if ssn_shape_ok(digits[:3], digits[3:5], digits[5:]):
            add("SSN", m.start(1), m.end(1), "labelled SSN", "high")
    for m in SSN.finditer(text):
        if ssn_shape_ok(*m.groups()) and not NOT_SSN_BEFORE.search(text[max(0, m.start() - 20):m.start()]):
            add("SSN", m.start(), m.end(), "SSN shape 3-2-4", "medium")
    for m in CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and luhn_ok(digits):
            add("CARD", m.start(), m.end(), "card number, Luhn checked", "high")
    for m in PHONE.finditer(text):
        add("PHONE", m.start(), m.end(), "US phone pattern", "medium")
    for m in DOB.finditer(text):
        add("DOB", m.start(1), m.end(1), "date after a birth keyword", "high")
    for m in ADDRESS.finditer(text):
        add("ADDRESS", m.start(), m.end(), "street number, name and suffix", "medium")
    for m in LABEL_NAME.finditer(text):
        add("NAME", m.start(1), m.end(1), "labelled name field", "high")
    for m in TITLE_NAME.finditer(text):
        span = m.group(1).rstrip()
        add("NAME", m.start(1), m.start(1) + len(span), "title before a name", "high")
    for m in CAP_WORD.finditer(text):
        if m.group().lower() in FIRST_NAMES:
            tail = SURNAME_AFTER.match(text, m.end())
            if tail:
                add("NAME", m.start(), tail.end(), "known first name + capitalized surname", "medium")
    return resolve(out)


def resolve(found: list[Finding]) -> list[Finding]:
    rank = {"high": 0, "medium": 1}
    keep: list[Finding] = []
    for f in sorted(found, key=lambda f: (rank[f.confidence], -(f.end - f.start), f.start)):
        if all(f.end <= k.start or f.start >= k.end for k in keep):
            keep.append(f)
    return sorted(keep, key=lambda f: f.start)


# Column headers that say what a whole cell holds. Matched after lowercasing and
# dropping spaces, dashes and underscores.
COLUMN_KINDS = {
    "name": "NAME", "fullname": "NAME", "firstname": "NAME", "lastname": "NAME", "surname": "NAME",
    "customer": "NAME", "customername": "NAME", "patient": "NAME", "patientname": "NAME",
    "contact": "NAME", "contactname": "NAME", "employee": "NAME", "employeename": "NAME",
    "email": "EMAIL", "emailaddress": "EMAIL", "mail": "EMAIL",
    "phone": "PHONE", "phonenumber": "PHONE", "mobile": "PHONE", "cell": "PHONE", "tel": "PHONE",
    "telephone": "PHONE",
    "ssn": "SSN", "socialsecuritynumber": "SSN", "socialsecurity": "SSN",
    "card": "CARD", "cardnumber": "CARD", "creditcard": "CARD", "ccnumber": "CARD", "pan": "CARD",
    "address": "ADDRESS", "streetaddress": "ADDRESS", "street": "ADDRESS", "address1": "ADDRESS",
    "addressline1": "ADDRESS", "homeaddress": "ADDRESS", "mailingaddress": "ADDRESS",
    "dob": "DOB", "dateofbirth": "DOB", "birthdate": "DOB", "birthday": "DOB",
}


def column_kind(header: str) -> str | None:
    return COLUMN_KINDS.get(re.sub(r"[\s_\-.]", "", header.strip().lower()))
