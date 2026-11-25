"""Command line: piired INPUT [INPUT ...] -o OUT_DIR [--pseudonym] [--types ...]"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from pii_redactor import __version__
from pii_redactor.detect import KINDS
from pii_redactor.files import redact_file, write_review
from pii_redactor.redact import Redactor


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="piired", description="Find and mask personal information in "
                                "CSV, Excel, text and PDF files. Works offline.")
    p.add_argument("inputs", nargs="+", type=Path, help="files to redact")
    p.add_argument("-o", "--out", type=Path, default=Path("redacted"), help="output folder (default redacted)")
    p.add_argument("--pseudonym", action="store_true",
                   help="replace with consistent tokens like [NAME_2] instead of [NAME]")
    p.add_argument("--types", default=",".join(KINDS),
                   help=f"comma list of kinds to redact (default all: {','.join(KINDS)})")
    p.add_argument("--review", type=Path, help="review sheet path (default OUT/review.xlsx)")
    p.add_argument("--version", action="version", version=f"piired {__version__}")
    a = p.parse_args(argv)
    try:
        r = Redactor(mode="pseudonym" if a.pseudonym else "mask",
                     kinds=tuple(k.strip().upper() for k in a.types.split(",") if k.strip()))
        written = [redact_file(src, a.out, r) for src in a.inputs]
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    review = a.review or a.out / "review.xlsx"
    write_review(r, review)
    by_kind = Counter(x.kind for x in r.rows)
    medium = sum(x.confidence == "medium" for x in r.rows)
    print(f"{len(a.inputs)} file(s): {len(r.rows)} replacements "
          f"({', '.join(f'{n} {k}' for k, n in sorted(by_kind.items())) or 'none'})")
    print(f"{medium} medium-confidence finding(s) to check in the review sheet")
    for w in written:
        print(f"Wrote {w}")
    print(f"Wrote {review}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
