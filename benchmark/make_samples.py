"""Write the synthetic sample files in samples/ (run: python -m benchmark.make_samples)."""

from __future__ import annotations

import csv
from pathlib import Path

from benchmark.generate import Gen, corpus

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "samples"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    g = Gen(21)
    with (OUT / "customers.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["customer_id", "Full name", "Email", "Phone", "Date of birth", "Notes"])
        for i, doc in enumerate(corpus(22, 12)):
            first = g.pick(["Maria", "Zuri", "Daniel", "Priya", "Patrick", "Ines"])
            name = f"{first} {g.pick(['Quillfeather', 'Ashgrove', 'Vantreese', 'Penwarden'])}"
            email, _ = g.email(name)
            phone, _ = g.phone()
            _, dob, _ = g.dob()
            w.writerow([f"C{1001 + i}", name, email, phone, dob, doc.text.replace("\n", " ").strip()])
    (OUT / "call-notes.txt").write_text(
        "\n\n".join(d.text.strip() for d in corpus(23, 8)) + "\n", encoding="utf-8", newline="\n")
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(OUT / "intake-form.pdf"), pagesize=letter)
    y = 720
    c.setFont("Helvetica-Bold", 14)
    c.drawString(72, y, "Client intake form (synthetic sample)")
    c.setFont("Helvetica", 11)
    for line in ["Name: Ottoline Brindlecombe", "Date of birth: 07/09/1984", "Phone: (859) 555-0142",
                 "Email: ottoline.brindlecombe@example.org", "Address: 318 Foxglove Lane, Fernhollow, TN 37601",
                 "SSN: 941-22-6083", "Emergency contact: Dr. Hollisford, 606-555-0188",
                 "Payment card: 4000 0012 3456 7899", "Referred by Maria Ashgrove. Appointment on 4/2/2026."]:
        y -= 22
        c.drawString(72, y, line)
    c.save()
    print("wrote", ", ".join(p.name for p in sorted(OUT.iterdir())))


if __name__ == "__main__":
    main()
