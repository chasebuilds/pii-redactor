# Benchmark

Written by `python -m benchmark.run_benchmark` (seed 7, 2,000 notes). Do not edit by hand.

## Method

`benchmark/generate.py` writes short, messy notes of the kind found in a CRM export or a support
ticket: a name, then six parts drawn at random from email, phone, SSN-shaped number, card number,
street address, date of birth, a second name, and decoys. Decoys look like personal information but
are not: order numbers with 16 digits, part numbers shaped like an SSN, appointment dates, invoice
numbers, capitalized phrases that start with a first name ("Grace Period", "April Showers sale"),
tracking numbers. Every value is invented; see the generator's docstring.

About a tenth of the plants are written in ways the rules are not built to catch (lowercase names,
"Lastname, First", spelled-out emails, unlabelled 9-digit numbers, PO boxes, a date with no birth
keyword). They stay in the counts, so recall below is what you would see on text like this, not on
clean text.

A finding is correct when its kind matches the planted kind and the spans overlap.

## Result

| Kind | Planted | Found correctly | Recall | False alarms | Precision |
|---|---:|---:|---:|---:|---:|
| NAME | 3,330 | 1,865 | 56.0% | 388 | 82.8% |
| EMAIL | 1,366 | 1,292 | 94.6% | 0 | 100.0% |
| PHONE | 1,359 | 1,217 | 89.6% | 0 | 100.0% |
| SSN | 1,328 | 1,127 | 84.9% | 0 | 100.0% |
| CARD | 1,296 | 1,296 | 100.0% | 62 | 95.4% |
| ADDRESS | 1,347 | 1,064 | 79.0% | 0 | 100.0% |
| DOB | 1,324 | 1,137 | 85.9% | 0 | 100.0% |
| **All** | 11,350 | 8,998 | **79.3%** | 450 | **95.2%** |

On the forms the rules are written for (leaving out the expected-miss forms and first names outside the list): 8,997 of 8,997 found (100.0%).

Speed: 3.20 million characters per second (434,898 characters in 0.14 s, one core).

## Recall by how the value was written

| Kind | How it was written | Found | Planted | Recall |
|---|---|---:|---:|---:|
| NAME | Lastname, First (expected miss) | 1 | 266 | 0.4% |
| NAME | all caps (expected miss) | 0 | 210 | 0.0% |
| NAME | all lowercase (expected miss) | 0 | 304 | 0.0% |
| NAME | first initial last | 335 | 335 | 100.0% |
| NAME | first initial last (first name not in list) | 0 | 167 | 0.0% |
| NAME | first last | 836 | 836 | 100.0% |
| NAME | first last (first name not in list) | 0 | 519 | 0.0% |
| NAME | title + surname | 693 | 693 | 100.0% |
| EMAIL | plain | 1,097 | 1,097 | 100.0% |
| EMAIL | spelled out (expected miss) | 0 | 74 | 0.0% |
| EMAIL | upper case | 195 | 195 | 100.0% |
| PHONE | (area) 555-01xx | 373 | 373 | 100.0% |
| PHONE | +1 with spaces | 164 | 164 | 100.0% |
| PHONE | 10 digits, no separators (expected miss) | 0 | 142 | 0.0% |
| PHONE | dashes | 374 | 374 | 100.0% |
| PHONE | dots | 204 | 204 | 100.0% |
| PHONE | with extension | 102 | 102 | 100.0% |
| SSN | 9 digits, no label (expected miss) | 0 | 201 | 0.0% |
| SSN | dashes | 710 | 710 | 100.0% |
| SSN | labelled, no dashes | 196 | 196 | 100.0% |
| SSN | spaces | 221 | 221 | 100.0% |
| CARD | amex grouping | 454 | 454 | 100.0% |
| CARD | contiguous | 212 | 212 | 100.0% |
| CARD | dashed | 198 | 198 | 100.0% |
| CARD | spaced | 432 | 432 | 100.0% |
| ADDRESS | PO box (expected miss) | 0 | 135 | 0.0% |
| ADDRESS | all lowercase (expected miss) | 0 | 148 | 0.0% |
| ADDRESS | street only | 446 | 446 | 100.0% |
| ADDRESS | street, city, state ZIP | 423 | 423 | 100.0% |
| ADDRESS | with apartment | 195 | 195 | 100.0% |
| DOB | Birthday - d Mon yyyy | 211 | 211 | 100.0% |
| DOB | DOB: mm/dd/yyyy | 392 | 392 | 100.0% |
| DOB | born on Month d, yyyy | 285 | 285 | 100.0% |
| DOB | date of birth yyyy-mm-dd | 249 | 249 | 100.0% |
| DOB | date with no birth keyword (expected miss) | 0 | 187 | 0.0% |

## What the false alarms were

| Kind | What it fired on (digits shown as 9) | Times |
|---|---|---:|
| NAME | `Martin Luther` | 62 |
| NAME | `April Showers` | 57 |
| NAME | `Grace Period` | 57 |
| NAME | `Rose Garden` | 56 |
| CARD | `9999-9999-9999-9999` | 62 |

## Limits

- Names are found by a list of about 240 common US first names plus a capitalized word after it,
  by a title (Mr., Ms., Dr.), or by a field label (`Name:`, `Customer:`). A first name outside the
  list with no title or label is missed, and so are lowercase or all-caps names and "Lastname, First".
  A capitalized phrase that starts with a listed first name ("April Showers") is a false alarm.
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
