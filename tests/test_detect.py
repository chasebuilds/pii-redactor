import pytest

from pii_redactor.detect import column_kind, find, luhn_ok


def kinds(text: str) -> list[tuple[str, str]]:
    return [(f.kind, f.text) for f in find(text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("mail jo.ann@example.com today", [("EMAIL", "jo.ann@example.com")]),
        ("call (555) 010-4477", [("PHONE", "(555) 010-4477")]),
        ("call 555.010.4477 or +1 555 010 4478", [("PHONE", "555.010.4477"), ("PHONE", "+1 555 010 4478")]),
        ("SSN 900-12-3456", [("SSN", "900-12-3456")]),
        ("social security number: 900123456", [("SSN", "900123456")]),
        ("card 4111 1111 1111 1111 on file", [("CARD", "4111 1111 1111 1111")]),
        ("DOB: 03/14/1987", [("DOB", "03/14/1987")]),
        ("born on March 4, 1990", [("DOB", "March 4, 1990")]),
        ("ship to 42 Hollow Pine Rd, Brookvale, KY 41501", [("ADDRESS", "42 Hollow Pine Rd, Brookvale, KY 41501")]),
        ("Name: Jordan T. Fairweather", [("NAME", "Jordan T. Fairweather")]),
        ("spoke with Ms. Quillfeather", [("NAME", "Quillfeather")]),
        ("Call Maria Quillfeather at noon", [("NAME", "Maria Quillfeather")]),
    ],
)
def test_finds_each_kind(text: str, expected: list[tuple[str, str]]) -> None:
    assert kinds(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "card 4111 1111 1111 1112",  # fails Luhn
        "SSN 000-12-3456",  # area 000 is never used
        "part no. 123-45-6789",  # product code, not an SSN
        "tracking 1Z12345678901234567",  # letters glued to digits
        "appointment on 3/14/2026",  # a date with no birth keyword
        "Order 1234 5678",  # too short for a card or phone
    ],
)
def test_ignores_lookalikes(text: str) -> None:
    assert find(text) == []


def test_overlaps_keep_the_stronger_finding() -> None:
    # The labelled SSN (high) wins over the bare 3-2-4 shape (medium) on the same digits.
    (f,) = find("SSN: 900-12-3456")
    assert f.rule == "labelled SSN" and f.confidence == "high"


def test_luhn() -> None:
    assert luhn_ok("4111111111111111")
    assert not luhn_ok("4111111111111112")


def test_column_kind() -> None:
    assert column_kind(" Full_Name ") == "NAME"
    assert column_kind("Date of Birth") == "DOB"
    assert column_kind("notes") is None


def test_only_requested_kinds() -> None:
    assert [f.kind for f in find("jo@example.com 555-010-4477", kinds=("PHONE",))] == ["PHONE"]


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("Note from call: MARIA LARKSPURROW about the order", "MARIA LARKSPURROW"),
        ("Spoke with Fairweather, Daniel today", "Fairweather, Daniel"),
        ("cc Penwarden, Chloe.", "Penwarden, Chloe"),
    ],
)
def test_v11_name_forms(text: str, found: str) -> None:
    assert [(f.kind, f.text) for f in find(text)] == [("NAME", found)]


@pytest.mark.parametrize(
    "text",
    [
        "the Grace Period ends Friday",
        "pick up at Will Call",
        "meet at Patrick Street Market",
        "Martin Luther King Day is a holiday",
        "Thanks, Maria",  # a greeting, not "Surname, First"
        "MARIA LLC filed today",  # code words after an all-caps first name
    ],
)
def test_v11_name_lookalikes(text: str) -> None:
    assert [f.text for f in find(text) if f.kind == "NAME"] == []


@pytest.mark.parametrize(
    ("header", "kind"),
    [
        ("Contact Email", "EMAIL"), ("home_phone", "PHONE"), ("CellNumber", "PHONE"), ("Billing Address", "ADDRESS"),
        ("Guardian full name", "NAME"), ("given_name", "NAME"), ("Patient DOB", "DOB"), ("cc number", "CARD"),
        ("Credit card number", "CARD"), ("Company name", None), ("file_name", None), ("Email address", "EMAIL"),
        ("IP address", None), ("notes", None),
    ],
)
def test_header_aliases(header: str, kind: str | None) -> None:
    assert column_kind(header) == kind
