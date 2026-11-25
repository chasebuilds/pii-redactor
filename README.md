# pii-redactor

[![ci](https://github.com/chasebuilds/pii-redactor/actions/workflows/ci.yml/badge.svg)](https://github.com/chasebuilds/pii-redactor/actions/workflows/ci.yml) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) [![MIT license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**[Live demo: try it in your browser](https://chasebuilds.github.io/pii-redactor/)**. Drop in your own file or run the bundled sample with one click. The real package runs in the page with Pyodide, so files never leave your browser.

[![The live demo after running the sample: the tool's summary, result tabs and output table](docs/demo.png)](https://chasebuilds.github.io/pii-redactor/)

Finds personal information in CSV, Excel, text and digital-PDF files and masks it: names, emails, phone numbers, SSN-shaped numbers, card numbers (Luhn checked), street addresses and dates of birth. You get the redacted files plus a review sheet that lists every replacement, where it was, which rule fired and how confident the rule is. A pseudonym mode replaces the same person, email or number with the same token everywhere (`[NAME_3]`), so a redacted file can still be analysed. Rules only, no model, no network calls.

## Measured result

Seeded synthetic notes with planted personal information and decoys, scored by `python -m benchmark.run_benchmark`. Every value is invented. Some plants are written in ways the rules are not built for (lowercase names, first names outside the list, spelled-out emails, PO boxes) and stay in the counts. Method, recall by format, every kind of false alarm and the limits: [BENCHMARK.md](BENCHMARK.md).

<!-- benchmark:start -->
| Kind | Planted | Found correctly | Recall | False alarms | Precision |
|---|---:|---:|---:|---:|---:|
| NAME | 3,330 | 2,172 | 65.2% | 62 | 97.2% |
| EMAIL | 1,366 | 1,292 | 94.6% | 0 | 100.0% |
| PHONE | 1,359 | 1,217 | 89.6% | 0 | 100.0% |
| SSN | 1,328 | 1,127 | 84.9% | 0 | 100.0% |
| CARD | 1,296 | 1,296 | 100.0% | 62 | 95.4% |
| ADDRESS | 1,347 | 1,064 | 79.0% | 0 | 100.0% |
| DOB | 1,324 | 1,137 | 85.9% | 0 | 100.0% |
| **All** | 11,350 | 9,305 | **82.0%** | 124 | **98.7%** |

On the forms the rules are written for (leaving out the expected-miss forms and first names outside the list): 9,305 of 9,305 found (100.0%).
<!-- benchmark:end -->

Names are the weak spot: a first name outside the built-in list of about 240 common US names is found only with a title (`Ms.`) or a field label (`Name:`), and lowercase names are not found. Read the medium-confidence rows (shaded yellow) in the review sheet before you share a redacted file.

## Quick start

Windows (on macOS or Linux use `python3` and `.venv/bin/` in place of `.venv\Scripts\`):

```
python -m venv .venv
.venv\Scripts\python -m pip install -q .
.venv\Scripts\piired samples\customers.csv samples\call-notes.txt samples\intake-form.pdf -o redacted --pseudonym
```

It prints:

```
3 file(s): 152 replacements (10 ADDRESS, 16 CARD, 23 DOB, 24 EMAIL, 37 NAME, 28 PHONE, 14 SSN)
48 medium-confidence finding(s) to check in the review sheet
Wrote redacted\customers-redacted.csv
Wrote redacted\call-notes-redacted.txt
Wrote redacted\intake-form-redacted.txt
Wrote redacted\review.xlsx
```

The samples in [`samples/`](samples/) are synthetic, and [`samples/out/`](samples/out/) holds the output of that command. The intake form comes back as:

```
Name: [NAME_32]
Date of birth: [DOB_23]
Phone: [PHONE_26]
Email: [EMAIL_24]
Address: [ADDRESS_10]
SSN: [SSN_14]
Emergency contact: Dr. [NAME_33], [PHONE_27]
Payment card: [CARD_16]
Referred by [NAME_34]. Appointment on 4/2/2026.
```

| Option | Effect |
|---|---|
| `-o DIR` | output folder (default `redacted`) |
| `--pseudonym` | `[NAME_2]` tokens that stay the same for the same value, instead of `[NAME]` |
| `--types NAME,EMAIL` | only these kinds (default all seven) |
| `--review FILE` | where to write the review sheet (default `DIR/review.xlsx`) |

## What it finds and how

| Kind | Rule | Confidence |
|---|---|---|
| EMAIL | address pattern | high |
| PHONE | US formats with separators, `+1`, extensions | medium |
| SSN | 3-2-4 digits, not area 000 or 666; 9 digits only after an SSN label; skipped after "part no.", "model", "order" | high when labelled, else medium |
| CARD | 13 to 19 digits with spaces or dashes that pass the Luhn check | high |
| ADDRESS | street number, capitalized street name and suffix, optional unit, city, state and ZIP | medium |
| DOB | a date after DOB, born, date of birth or birthday | high |
| NAME | a field label (`Name:`, `Customer:`), a title (`Mr.`, `Dr.`), or a listed first name in `First Last`, `FIRST LAST` or `Last, First`, unless the other word is a place, business or calendar word | high, high, medium |

In CSV and Excel files a column whose header names a kind is replaced whole. Headers are matched on their words, so `Email`, `contact_email`, `CellNumber`, `Billing Address`, `Guardian full name` and `Patient DOB` all count, while `Company name`, `file_name` and `IP address` do not. Other cells are scanned like text. PDFs are read with pypdf and written out as text; scanned PDFs have no text to read.

## Python

```python
from pii_redactor import Redactor, find

find("Call Ms. Quillfeather at 555-010-4477")
r = Redactor(mode="pseudonym")
r.text("Maria Ashgrove, maria@example.com", "note 1")   # '[NAME_1], [EMAIL_1]'
r.rows                                                  # review rows: location, kind, found, replacement, rule, confidence
```

## Development

```
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m mypy
.venv\Scripts\python -m pytest --cov
.venv\Scripts\python -m benchmark.run_benchmark
```

## License

MIT, Chase Builds.

## More from Chase Builds

- **[pdf-qa-local](https://github.com/chasebuilds/pdf-qa-local)**: Ask questions about your PDFs with AI that runs on your own computer, so documents never leave the office.
- **[site-security-check](https://github.com/chasebuilds/site-security-check)**: A gentle, passive checkup of your own website, with a plain-English grade and fixes in order. ([live demo](https://chasebuilds.github.io/site-security-check/))
- **[lead-list-qa](https://github.com/chasebuilds/lead-list-qa)**: Offline quality checks for B2B contact lists: email and phone format, duplicates, role and free-mail addresses, title buckets. ([live demo](https://chasebuilds.github.io/lead-list-qa/))

[All projects, sorted by industry](https://github.com/chasebuilds) · [chasebuilds.github.io](https://chasebuilds.github.io)
