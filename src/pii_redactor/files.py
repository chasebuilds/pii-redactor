"""Read a CSV, Excel, text or PDF file, redact it, and write the result next to a review sheet."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from pii_redactor.redact import Redactor

TEXT_SUFFIXES = {".txt", ".md", ".log", ".text"}
TABLE_SUFFIXES = {".csv", ".tsv"}


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def output_path(src: Path, out_dir: Path) -> Path:
    suffix = ".txt" if src.suffix.lower() == ".pdf" else src.suffix
    return out_dir / f"{src.stem}-redacted{suffix}"


def redact_file(src: Path, out_dir: Path, r: Redactor) -> Path:
    """Redact one file into out_dir and return the path written. PDFs become text."""
    suffix = src.suffix.lower()
    dest = output_path(src, out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if suffix in TABLE_SUFFIXES:
        text = read_text(src)
        delim = "\t" if suffix == ".tsv" else (csv.Sniffer().sniff(text[:4096], ",;\t|").delimiter
                                                if text.strip() else ",")
        rows = list(csv.reader(io.StringIO(text), delimiter=delim))
        header = rows[0] if rows else []
        out_rows = [header] + [
            [r.cell(v, header[c] if c < len(header) else "", f"{src.name} row {i + 2} {name(header, c)}")
             for c, v in enumerate(row)]
            for i, row in enumerate(rows[1:])
        ]
        with dest.open("w", newline="", encoding="utf-8") as fh:
            csv.writer(fh, delimiter=delim).writerows(out_rows)
    elif suffix in (".xlsx", ".xlsm"):
        wb = load_workbook(src)
        for ws in wb.worksheets:
            header = [str(c.value or "") for c in next(ws.iter_rows(max_row=1), ())]
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    if isinstance(cell.value, str):
                        c = cell.column - 1
                        cell.value = r.cell(cell.value, header[c] if c < len(header) else "",
                                            f"{src.name} {ws.title}!{cell.coordinate} {name(header, c)}")
        dest = dest.with_suffix(".xlsx")
        wb.save(dest)
    elif suffix == ".pdf":
        from pypdf import PdfReader  # only needed for PDFs

        pages = []
        for n, page in enumerate(PdfReader(str(src)).pages, start=1):
            text = page.extract_text() or ""
            lines = [r.text(line, f"{src.name} page {n} line {k}") for k, line in enumerate(text.splitlines(), 1)]
            pages.append(f"--- page {n} ---\n" + "\n".join(lines))
        dest.write_text("\n\n".join(pages) + "\n", encoding="utf-8")
    elif suffix in TEXT_SUFFIXES:
        lines = read_text(src).splitlines()
        dest.write_text("\n".join(r.text(line, f"{src.name} line {k}") for k, line in enumerate(lines, 1)) + "\n",
                        encoding="utf-8")
    else:
        raise ValueError(f"{src.name}: unsupported file type {src.suffix!r}")
    return dest


def name(header: list[str], c: int) -> str:
    return f"({header[c]})" if c < len(header) and header[c] else f"(column {c + 1})"


def write_review(r: Redactor, path: Path) -> None:
    """Review sheet: one row per replacement, plus a summary by kind."""
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Review"
    head = ["Location", "Kind", "Found", "Replaced with", "Rule", "Confidence"]
    ws.append(head)
    for x in r.rows:
        ws.append([x.location, x.kind, x.found, x.replacement, x.rule, x.confidence])
    medium = PatternFill("solid", fgColor="FFF2CC")
    for row in ws.iter_rows(min_row=2):
        if row[5].value == "medium":
            for c in row:
                c.fill = medium
    for c in ws[1]:
        c.font = Font(bold=True)
    for col, width in zip("ABCDEF", (40, 10, 34, 16, 38, 11), strict=True):
        ws.column_dimensions[col].width = width
    ws.freeze_panes = "A2"
    s = wb.create_sheet("Summary")
    s.append(["Kind", "Found", "High confidence", "Medium confidence (check these)"])
    kinds = sorted({x.kind for x in r.rows})
    for k in kinds:
        rows = [x for x in r.rows if x.kind == k]
        s.append([k, len(rows), sum(x.confidence == "high" for x in rows),
                  sum(x.confidence == "medium" for x in rows)])
    s.append(["Total", len(r.rows), sum(x.confidence == "high" for x in r.rows),
              sum(x.confidence == "medium" for x in r.rows)])
    for c in s[1]:
        c.font = Font(bold=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
