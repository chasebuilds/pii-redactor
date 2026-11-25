import csv
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from pii_redactor.cli import main
from pii_redactor.files import redact_file, write_review
from pii_redactor.redact import Redactor


def test_mask_mode() -> None:
    r = Redactor()
    out = r.text("Call Maria Quillfeather at 555-010-4477", "t")
    assert out == "Call [NAME] at [PHONE]"
    assert [x.kind for x in r.rows] == ["NAME", "PHONE"]


def test_pseudonyms_are_consistent_across_formats() -> None:
    r = Redactor(mode="pseudonym")
    a = r.text("Maria Quillfeather 555-010-4477 jo@example.com", "a")
    b = r.text("maria  quillfeather (555) 010-4477 JO@EXAMPLE.COM", "b")
    c = r.text("Robert Ashgrove 555-010-9999", "c")
    assert a == "[NAME_1] [PHONE_1] [EMAIL_1]"
    assert b == "maria  quillfeather [PHONE_1] [EMAIL_1]"  # lowercase name is not found (documented)
    assert c == "[NAME_2] [PHONE_2]"


def test_bad_options() -> None:
    with pytest.raises(ValueError):
        Redactor(mode="hash")
    with pytest.raises(ValueError):
        Redactor(kinds=("NAME", "IBAN"))


def test_csv_uses_column_headers(tmp_path: Path) -> None:
    src = tmp_path / "people.csv"
    src.write_text("Full name,Email,Notes\nZuri Penwarden,zp@example.com,prefers Ms. Penwarden\n", encoding="utf-8")
    r = Redactor()
    dest = redact_file(src, tmp_path / "out", r)
    rows = list(csv.reader(dest.open(encoding="utf-8")))
    assert rows[1] == ["[NAME]", "[EMAIL]", "prefers Ms. [NAME]"]
    assert r.rows[0].rule == "column header 'Full name'"
    assert "row 2 (Full name)" in r.rows[0].location


def test_xlsx_and_review(tmp_path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(["Customer", "Phone", "Qty"])
    ws.append(["Kenji Marchbank", "555-010-1234", 3])
    src = tmp_path / "book.xlsx"
    wb.save(src)
    r = Redactor()
    dest = redact_file(src, tmp_path / "out", r)
    out = load_workbook(dest).active
    assert out is not None
    assert [c.value for c in out[2]] == ["[NAME]", "[PHONE]", 3]
    review = tmp_path / "out" / "review.xlsx"
    write_review(r, review)
    rb = load_workbook(review)
    assert rb.sheetnames == ["Review", "Summary"]
    assert rb["Summary"]["A4"].value == "Total" and rb["Summary"]["B4"].value == 2


def test_text_and_pdf(tmp_path: Path) -> None:
    from reportlab.pdfgen import canvas

    pdf = tmp_path / "letter.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(72, 720, "Dear Mr. Grimsbury, your card 4111 1111 1111 1111 was charged.")
    c.save()
    txt = tmp_path / "note.txt"
    txt.write_text("DOB: 01/02/1980\nnothing here\n", encoding="utf-8")
    r = Redactor()
    pdf_out = redact_file(pdf, tmp_path / "out", r)
    txt_out = redact_file(txt, tmp_path / "out", r)
    assert pdf_out.suffix == ".txt" and "[NAME]" in pdf_out.read_text() and "[CARD]" in pdf_out.read_text()
    assert txt_out.read_text().splitlines() == ["DOB: [DOB]", "nothing here"]


def test_unsupported(tmp_path: Path) -> None:
    src = tmp_path / "x.docx"
    src.write_bytes(b"")
    with pytest.raises(ValueError):
        redact_file(src, tmp_path, Redactor())


def test_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = tmp_path / "n.txt"
    src.write_text("Ms. Tallowmere 555-010-2222\n", encoding="utf-8")
    assert main([str(src), "-o", str(tmp_path / "o"), "--pseudonym"]) == 0
    out = capsys.readouterr().out
    assert "2 replacements (1 NAME, 1 PHONE)" in out
    assert (tmp_path / "o" / "n-redacted.txt").read_text().strip() == "Ms. [NAME_1] [PHONE_1]"
    assert main([str(tmp_path / "missing.txt"), "-o", str(tmp_path / "o")]) == 2
    assert main([str(src), "--types", "NAME,IBAN"]) == 2
