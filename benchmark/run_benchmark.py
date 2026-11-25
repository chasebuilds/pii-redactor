"""Score the detector on the seeded synthetic corpus and write BENCHMARK.md.

Run: python -m benchmark.run_benchmark [--seed 7] [--docs 2000]

A finding counts as correct when it has the planted kind and overlaps the planted span.
Each planted value can be matched once. Findings that match nothing are false alarms.
Numbers in BENCHMARK.md and the README table come only from this script.
"""

from __future__ import annotations

import argparse
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

from benchmark.generate import corpus
from pii_redactor.detect import KINDS, find

ROOT = Path(__file__).resolve().parent.parent
HELD_OUT = (1, 2, 3)


def score(seed: int, n: int) -> dict[str, object]:
    docs = corpus(seed, n)
    tp, fp, fn = Counter[str](), Counter[str](), Counter[str]()
    by_tag: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])  # found, planted
    fp_examples: dict[str, Counter[str]] = defaultdict(Counter)
    chars = 0
    t0 = time.perf_counter()
    for d in docs:
        chars += len(d.text)
        found = find(d.text)
        used: set[int] = set()
        for kind, s, e, tag in d.spans:
            hit = next((i for i, f in enumerate(found) if i not in used and f.kind == kind
                        and f.start < e and f.end > s), None)
            by_tag[(kind, tag)][1] += 1
            if hit is None:
                fn[kind] += 1
            else:
                used.add(hit)
                tp[kind] += 1
                by_tag[(kind, tag)][0] += 1
        for i, f in enumerate(found):
            if i not in used:
                fp[f.kind] += 1
                fp_examples[f.kind][re.sub(r"\d", "9", f.text)[:40]] += 1
    secs = time.perf_counter() - t0
    return {"tp": tp, "fp": fp, "fn": fn, "by_tag": by_tag, "fp_examples": fp_examples,
            "docs": n, "chars": chars, "secs": secs, "seed": seed}


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.1f}%" if b else "n/a"


def table(res: dict[str, object]) -> str:
    tp, fp, fn = res["tp"], res["fp"], res["fn"]
    assert isinstance(tp, Counter) and isinstance(fp, Counter) and isinstance(fn, Counter)
    lines = ["| Kind | Planted | Found correctly | Recall | False alarms | Precision |",
             "|---|---:|---:|---:|---:|---:|"]
    for k in KINDS:
        planted = tp[k] + fn[k]
        lines.append(f"| {k} | {planted:,} | {tp[k]:,} | {pct(tp[k], planted)} | {fp[k]:,} | "
                     f"{pct(tp[k], tp[k] + fp[k])} |")
    T, F, N = sum(tp.values()), sum(fp.values()), sum(fn.values())
    lines.append(f"| **All** | {T + N:,} | {T:,} | **{pct(T, T + N)}** | {F:,} | **{pct(T, T + F)}** |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--docs", type=int, default=2000)
    a = ap.parse_args()
    res = score(a.seed, a.docs)
    # The rules were tuned on the main seed; these seeds were not looked at while tuning.
    held = ["| Seed | Name recall | Name precision | All recall | All precision |", "|---:|---:|---:|---:|---:|"]
    for s in HELD_OUT:
        h = score(s, a.docs)
        tp, fp, fn = h["tp"], h["fp"], h["fn"]
        assert isinstance(tp, Counter) and isinstance(fp, Counter) and isinstance(fn, Counter)
        T, F, N = sum(tp.values()), sum(fp.values()), sum(fn.values())
        name_r, name_p = pct(tp["NAME"], tp["NAME"] + fn["NAME"]), pct(tp["NAME"], tp["NAME"] + fp["NAME"])
        held.append(f"| {s} | {name_r} | {name_p} | {pct(T, T + N)} | {pct(T, T + F)} |")
    by_tag = res["by_tag"]
    fp_examples = res["fp_examples"]
    assert isinstance(by_tag, dict) and isinstance(fp_examples, dict)
    tags = ["| Kind | How it was written | Found | Planted | Recall |", "|---|---|---:|---:|---:|"]
    for (kind, tag), (hit, planted) in sorted(by_tag.items(), key=lambda kv: (KINDS.index(kv[0][0]), kv[0][1])):
        tags.append(f"| {kind} | {tag} | {hit:,} | {planted:,} | {pct(hit, planted)} |")
    fps = ["| Kind | What it fired on (digits shown as 9) | Times |", "|---|---|---:|"]
    for kind in KINDS:
        for text, n in fp_examples.get(kind, Counter()).most_common(4):
            fps.append(f"| {kind} | `{text}` | {n:,} |")
    rate = res["chars"] / res["secs"] / 1e6 if res["secs"] else 0.0  # type: ignore[operator]
    targeted = [(h, n) for (_k, tag), (h, n) in by_tag.items()
                if "expected miss" not in tag and "not in list" not in tag]
    th, tn = sum(h for h, _ in targeted), sum(n for _, n in targeted)
    summary = table(res) + (
        f"\n\nOn the forms the rules are written for (leaving out the expected-miss forms and first names"
        f" outside the list): {th:,} of {tn:,} found ({pct(th, tn)}).")
    md = f"""# Benchmark

Written by `python -m benchmark.run_benchmark` (seed {res["seed"]}, {res["docs"]:,} notes). Do not edit by hand.

## Method

`benchmark/generate.py` writes short, messy notes of the kind found in a CRM export or a support
ticket: a name, then six parts drawn at random from email, phone, SSN-shaped number, card number,
street address, date of birth, a second name, and decoys. Decoys look like personal information but
are not: order numbers with 16 digits, part numbers shaped like an SSN, appointment dates, invoice
numbers, capitalized phrases that start with a first name ("Grace Period", "April Showers sale"),
tracking numbers. Every value is invented; see the generator's docstring.

Some plants are written in ways the rules are not built to catch (lowercase names,
first names outside the built-in list, spelled-out emails, unlabelled 9-digit numbers, PO boxes, a date with no birth
keyword). They stay in the counts, so recall below is what you would see on text like this, not on
clean text.

A finding is correct when its kind matches the planted kind and the spans overlap.

## Result

{summary}

Same {res["docs"]:,}-note size on seeds the rules were not tuned on:

{chr(10).join(held)}

Speed: {rate:.2f} million characters per second ({res["chars"]:,} characters in {res["secs"]:.2f} s, one core).

## Recall by how the value was written

{chr(10).join(tags)}

## What the false alarms were

{chr(10).join(fps)}

## Limits

- Names are found by a list of about 240 common US first names, in three shapes: "First Last",
  "LAST, FIRST" in capitals (all caps) and "Last, First"; or by a title (Mr., Ms., Dr.) or a field
  label (`Name:`, `Customer:`). A first name outside the list with no title or label is missed, and so
  are lowercase names. A pair is skipped when the second word is a place, business or calendar word
  ("Grace Period", "Patrick Street", "Martin Luther"). A capitalized phrase that starts with a listed
  first name and ends in some other word ("April Showers") is still a false alarm.
- Phone numbers are US formats with separators. Ten digits in a row are not flagged, to avoid
  catching order and account numbers.
- An SSN-shaped number (3-2-4 digits) is flagged unless a word like "part no.", "model", "order"
  or "invoice" comes right before it. A part number with no such word is flagged, so check the
  medium-confidence rows in the review sheet. Nine digits in a row are flagged only after an SSN label.
- Card numbers must pass the Luhn check, so a random 16-digit order number is flagged about one time
  in ten (the share of random numbers that happen to pass).
- Dates of birth are found only after a keyword (DOB, born, date of birth, birthday).
- Addresses need a street number, a capitalized street name and a suffix (St, Rd, Ave...). PO boxes,
  rural routes and lowercase addresses are missed.
- Scanned PDFs have no text layer; the tool reads only digital PDF text and writes it out as text.
- These figures come from synthetic notes. Real files have their own habits; read the review sheet.
"""
    (ROOT / "BENCHMARK.md").write_text(md, encoding="utf-8", newline="\n")
    readme = ROOT / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8")
        new = re.sub(r"(<!-- benchmark:start -->\n).*?(\n<!-- benchmark:end -->)",
                     lambda m: m.group(1) + summary + m.group(2), text, flags=re.S)
        readme.write_text(new, encoding="utf-8", newline="\n")
    print(summary)


if __name__ == "__main__":
    main()
