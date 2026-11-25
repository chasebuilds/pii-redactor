window.DEMO = {
  repo: "pii-redactor",
  title: "pii-redactor",
  tagline: "Drop in CSV, Excel, text or PDF files. Names, emails, phones, SSNs, card numbers, addresses and dates of birth are masked, and a review sheet lists every replacement with the rule that fired.",
  pkg: "pii_redactor",
  packages: ["openpyxl", "pypdf"],
  inputs: [
    { id: "files", label: "Files to redact (CSV, XLSX, TXT, PDF)", accept: ".csv,.tsv,.xlsx,.xlsm,.txt,.md,.log,.pdf", multiple: true,
      sample: ["samples/customers.csv", "samples/call-notes.txt", "samples/intake-form.pdf"] },
  ],
  options: [
    { id: "pseudonym", label: "Consistent pseudonyms ([NAME_2]) instead of [NAME]", type: "checkbox", value: true },
    { id: "types", label: "Kinds", type: "text", value: "NAME,EMAIL,PHONE,SSN,CARD,ADDRESS,DOB" },
  ],
  sampleNote: 'The sample is three synthetic files with invented people: <a href="samples/customers.csv">customers.csv</a>, <a href="samples/call-notes.txt">call-notes.txt</a> and <a href="samples/intake-form.pdf">intake-form.pdf</a>. Some values are written in ways the rules miss on purpose (an all-caps name, a PO box, ten digits with no separators), so you can see what to check by hand. PDFs come back as text.',
  python: `
from pathlib import Path
from pii_redactor.cli import main as cli_main

def run(paths, opts):
    out = Path("/work/redacted")
    argv = [*paths["files"], "-o", str(out), "--types", opts.get("types", "").strip() or "NAME,EMAIL,PHONE,SSN,CARD,ADDRESS,DOB"]
    if opts.get("pseudonym"):
        argv.append("--pseudonym")
    code, log = run_cli(cli_main, argv)
    review = out / "review.xlsx"
    if code != 0 or not review.exists():
        return {"ok": False, "log": log, "sheets": [], "download": None}
    sheets = sheets_from_xlsx(str(review))
    for p in sorted(out.iterdir()):
        if p.suffix == ".csv":
            sheets.append(sheet_from_csv(str(p), p.name))
        elif p.suffix == ".txt":
            lines = p.read_text(encoding="utf-8").splitlines()
            sheets.append({"name": p.name, "rows": [["text"]] + [[ln] for ln in lines[:200]], "fills": None, "total": len(lines)})
        elif p.suffix == ".xlsx" and p.name != "review.xlsx":
            for s in sheets_from_xlsx(str(p)):
                s["name"] = p.name + " " + s["name"]
                sheets.append(s)
    return {"ok": True, "log": log, "sheets": sheets, "download": zip_dir(str(out), "/work/redacted.zip")}
`,
};
