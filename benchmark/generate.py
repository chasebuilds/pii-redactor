"""Seeded synthetic notes with planted personal information and known spans.

Every value is invented: surnames are made up, emails use example.com/.org/.test, phones
use the 555-01xx fiction range, SSN-shaped numbers start with 9 (never issued as SSNs),
card numbers use test prefixes (4000 00, 5555 55, 3782 82) with a valid Luhn digit.

Some plants are written the way real people write them and the rules are expected to miss
(lowercase names, first names outside the list, spelled-out emails, unlabelled 9-digit numbers, PO boxes).
Decoys that look like personal info but are not (order numbers, part numbers, appointment
dates, capitalized phrases) are mixed in to measure false alarms.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

FIRST_IN_LIST = ["Maria", "James", "Linda", "Robert", "Grace", "Daniel", "Olivia", "Ethan", "Hannah", "Samuel",
                 "Chloe", "Vincent", "Rachel", "Oscar", "Teresa",
                 "Martin", "Julia", "Kevin", "Diana", "Patrick"]
FIRST_NOT_IN_LIST = ["Zuri", "Thaddeus", "Ines", "Kenji", "Priya", "Mateo", "Anouk", "Bodhi", "Leilani", "Soren",
                     "Ottoline", "Ravi", "Yusra", "Caspian"]
SURNAMES = ["Quillfeather", "Ashgrove", "Fairweather", "Brindlecombe", "Tallowmere", "Vantreese", "Dunmoreland",
            "Kestrelwood", "Marchbank", "Hollisford", "McAverty", "O'Brannick", "Thistlewaite", "Penwarden",
            "Larkspurrow", "Okonkwo-Bell", "Featherstonaugh", "Grimsbury"]
STREETS = ["Hollow Pine", "Cedar Bluff", "Quarry Mill", "Larkin", "Foxglove", "Willow Creek", "Stonegate", "Juniper"]
SUFFIXES = ["Rd", "Road", "St", "Street", "Ave", "Lane", "Dr", "Court", "Way"]
CITIES = [("Brookvale", "KY", "41501"), ("Dunmore", "OH", "45601"), ("Fernhollow", "TN", "37601"),
          ("Cedar Falls", "WV", "25801")]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
DECOY_PHRASES = ["Grace Period", "Mark Down", "April Showers sale", "Victoria Station", "Patrick Street Market",
                 "Martin Luther King Day", "Rose Garden Plaza"]


@dataclass
class Doc:
    text: str = ""
    spans: list[tuple[str, int, int, str]] = field(default_factory=list)  # kind, start, end, tag

    def add(self, s: str) -> None:
        self.text += s

    def plant(self, kind: str, value: str, tag: str) -> None:
        self.spans.append((kind, len(self.text), len(self.text) + len(value), tag))
        self.text += value


def luhn_digit(body: str) -> str:
    total = 0
    for i, ch in enumerate(reversed(body)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return str((10 - total % 10) % 10)


class Gen:
    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)

    def pick(self, xs: list[str]) -> str:
        return self.rng.choice(xs)

    def name(self) -> tuple[str, str]:
        r = self.rng.random()
        first = self.pick(FIRST_IN_LIST if self.rng.random() < 0.65 else FIRST_NOT_IN_LIST)
        last = self.pick(SURNAMES)
        listed = first in FIRST_IN_LIST
        if r < 0.40:
            return f"{first} {last}", "first last" + ("" if listed else " (first name not in list)")
        if r < 0.55:
            return f"{first} {self.pick(list('ABCDEJKLMRT'))}. {last}", "first initial last" + (
                "" if listed else " (first name not in list)")
        if r < 0.75:
            return f"{self.pick(['Mr.', 'Ms.', 'Dr.', 'Mrs.'])} {last}", "title + surname"
        if r < 0.85:
            return f"{first.lower()} {last.lower()}", "all lowercase (expected miss)"
        if r < 0.93:
            return f"{last}, {first}", "Lastname, First" + ("" if listed else " (first name not in list)")
        return f"{first.upper()} {last.upper()}", "all caps" + ("" if listed else " (first name not in list)")

    def email(self, person: str) -> tuple[str, str]:
        user = "".join(c for c in person.lower().replace(" ", ".") if c.isalnum() or c == ".").strip(".") or "user"
        host = self.pick(["example.com", "example.org", "mail.test", "example.net"])
        if self.rng.random() < 0.06:
            return f"{user} at {host.replace('.', ' dot ')}", "spelled out (expected miss)"
        if self.rng.random() < 0.15:
            return f"{user.upper()}@{host.upper()}", "upper case"
        return f"{user}{self.rng.randint(1, 99)}@{host}", "plain"

    def phone(self) -> tuple[str, str]:
        a, b = self.pick(["555", "202", "606", "859"]), f"01{self.rng.randint(0, 99):02d}"
        r = self.rng.random()
        if r < 0.3:
            return f"({a}) 555-{b}", "(area) 555-01xx"
        if r < 0.55:
            return f"{a}-555-{b}", "dashes"
        if r < 0.7:
            return f"{a}.555.{b}", "dots"
        if r < 0.82:
            return f"+1 {a} 555 {b}", "+1 with spaces"
        if r < 0.9:
            return f"{a}-555-{b} ext. {self.rng.randint(10, 999)}", "with extension"
        return f"{a}555{b}", "10 digits, no separators (expected miss)"

    def ssn(self) -> tuple[str, str, str]:
        a, g = f"9{self.rng.randint(0, 99):02d}", f"{self.rng.randint(1, 99):02d}"
        s = f"{self.rng.randint(1, 9999):04d}"
        r = self.rng.random()
        if r < 0.55:
            return "SSN ", f"{a}-{g}-{s}", "dashes"
        if r < 0.7:
            return "social security number: ", f"{a}{g}{s}", "labelled, no dashes"
        if r < 0.85:
            return "ss# ", f"{a} {g} {s}", "spaces"
        return "id ", f"{a}{g}{s}", "9 digits, no label (expected miss)"

    def card(self) -> tuple[str, str]:
        prefix, length = self.pick([("400000", 16), ("555555", 16), ("378282", 15)])
        body = prefix + "".join(str(self.rng.randint(0, 9)) for _ in range(length - len(prefix) - 1))
        num = body + luhn_digit(body)
        r = self.rng.random()
        if length == 15:
            return f"{num[:4]} {num[4:10]} {num[10:]}", "amex grouping"
        if r < 0.5:
            return " ".join(num[i:i + 4] for i in range(0, 16, 4)), "spaced"
        if r < 0.75:
            return "-".join(num[i:i + 4] for i in range(0, 16, 4)), "dashed"
        return num, "contiguous"

    def address(self) -> tuple[str, str]:
        n = self.rng.randint(3, 9800)
        street = f"{n} {self.pick(STREETS)} {self.pick(SUFFIXES)}"
        city, st, z = self.pick(CITIES)
        r = self.rng.random()
        if r < 0.35:
            return street, "street only"
        if r < 0.65:
            return f"{street}, {city}, {st} {z}", "street, city, state ZIP"
        if r < 0.8:
            return f"{street}, Apt {self.rng.randint(1, 40)}, {city}, {st} {z}", "with apartment"
        if r < 0.9:
            return f"{street.lower()}", "all lowercase (expected miss)"
        return f"PO Box {self.rng.randint(10, 999)}, {city}, {st} {z}", "PO box (expected miss)"

    def dob(self) -> tuple[str, str, str]:
        y, m, d = self.rng.randint(1940, 2006), self.rng.randint(1, 12), self.rng.randint(1, 28)
        r = self.rng.random()
        if r < 0.3:
            return "DOB: ", f"{m:02d}/{d:02d}/{y}", "DOB: mm/dd/yyyy"
        if r < 0.5:
            return "born on ", f"{MONTHS[m - 1]} {d}, {y}", "born on Month d, yyyy"
        if r < 0.7:
            return "date of birth ", f"{y}-{m:02d}-{d:02d}", "date of birth yyyy-mm-dd"
        if r < 0.85:
            return "Birthday - ", f"{d} {MONTHS[m - 1][:3]} {y}", "Birthday - d Mon yyyy"
        return "she turned 30 in ", f"{m}/{d}/{y}", "date with no birth keyword (expected miss)"


def document(g: Gen) -> Doc:
    d = Doc()
    person, ntag = g.name()
    lead = g.pick(["Spoke with ", "Note from call: ", "Customer ", "Re: ", "Visit by "])
    d.add(lead)
    d.plant("NAME", person, ntag)
    d.add(g.pick([" about the order. ", " asked for a callback. ", " called twice today; ", ". "]))
    parts = g.rng.sample(["email", "phone", "ssn", "card", "address", "dob", "decoy", "decoy", "name2"], 6)
    for part in parts:
        if part == "email":
            v, t = g.email(person)
            d.add(g.pick(["Email ", "e-mail: ", "reach them at ", "Contact "]))
            d.plant("EMAIL", v, t)
        elif part == "phone":
            v, t = g.phone()
            d.add(g.pick(["Phone ", "cell: ", "call back on ", "Tel. "]))
            d.plant("PHONE", v, t)
        elif part == "ssn":
            label, v, t = g.ssn()
            d.add(label)
            d.plant("SSN", v, t)
        elif part == "card":
            v, t = g.card()
            d.add(g.pick(["Card on file ", "paid with card ", "CC: "]))
            d.plant("CARD", v, t)
        elif part == "address":
            v, t = g.address()
            d.add(g.pick(["Ship to ", "lives at ", "Address: ", "mail to "]))
            d.plant("ADDRESS", v, t)
        elif part == "dob":
            label, v, t = g.dob()
            d.add(label)
            d.plant("DOB", v, t)
        elif part == "name2":
            v, t = g.name()
            d.add(g.pick(["Spouse ", "cc ", "manager is ", "referred by "]))
            d.plant("NAME", v, t)
        else:
            d.add(decoy(g))
        d.add(g.pick([". ", "; ", ", ", ".\n", " - ", "  "]))
    return d


def decoy(g: Gen) -> str:
    r = g.rng.random()
    if r < 0.2:
        body = "".join(str(g.rng.randint(0, 9)) for _ in range(16))
        return f"Order #{body[:4]}-{body[4:8]}-{body[8:12]}-{body[12:]}"
    if r < 0.35:
        return f"part no. {g.rng.randint(100, 899)}-{g.rng.randint(10, 99)}-{g.rng.randint(1000, 9999)}"
    if r < 0.5:
        return f"appointment on {g.rng.randint(1, 12)}/{g.rng.randint(1, 28)}/2026"
    if r < 0.65:
        return f"invoice INV-{g.rng.randint(2020, 2026)}-{g.rng.randint(1, 9999):04d}, qty {g.rng.randint(1, 40)}"
    if r < 0.8:
        return f"see the {g.pick(DECOY_PHRASES)} notes"
    if r < 0.9:
        return f"tracking 1Z{g.rng.randint(10**9, 10**10 - 1)}{g.rng.randint(10**5, 10**6 - 1)}"
    return f"room {g.rng.randint(100, 999)}, floor {g.rng.randint(1, 9)}"


def corpus(seed: int, n: int) -> list[Doc]:
    g = Gen(seed)
    return [document(g) for _ in range(n)]
