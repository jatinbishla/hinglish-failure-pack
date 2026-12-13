"""Generate recording/record_sheet.csv (id, text, target filename) from scenarios.jsonl.

    python recording/make_record_sheet.py
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def build_rows(scenarios: Path) -> list[dict[str, str]]:
    rows = []
    for line in scenarios.read_text(encoding="utf-8").splitlines():
        if line.strip():
            sc = json.loads(line)
            rows.append({"id": sc["id"], "text": sc["text"], "target_filename": f"{sc['id']}.wav"})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenarios", type=Path, default=ROOT / "failurepack/scenarios/scenarios.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT / "recording/record_sheet.csv")
    args = ap.parse_args()
    if not args.scenarios.exists():
        print(f"error: {args.scenarios} not found yet")
        return 1
    rows = build_rows(args.scenarios)
    with args.out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "text", "target_filename"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
