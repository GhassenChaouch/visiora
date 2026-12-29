"""Check the dataset before training. Run: python ml/check_data.py"""
import csv
import hashlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
LABELS = {"human", "ai"}
problems, seen, rows, listed = [], {}, [], set()

with (ROOT / "manifest.csv").open(encoding="utf-8-sig", newline="") as f:
    for line, row in enumerate(csv.DictReader(f), 2):
        path = ROOT / "data" / (row["file"] or "")
        if not row["file"] or not path.is_file():
            problems.append(f"line {line}: file not found: {row['file']!r}")
            continue
        listed.add(path.resolve())
        if row["label"] not in LABELS:
            problems.append(f"line {line}: label must be one of {sorted(LABELS)}")
        for column in ("source", "group", "rights"):
            if not (row[column] or "").strip():
                problems.append(f"line {line}: {column} is empty")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in seen:
            problems.append(f"line {line}: same image as line {seen[digest]}")
        seen.setdefault(digest, line)
        rows.append(row)

data = ROOT / "data"
if data.exists():
    for path in data.rglob("*"):
        if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"} and path.resolve() not in listed:
            problems.append(f"not in manifest: {path.relative_to(data)}")

print("Images per label:", dict(Counter(r["label"] for r in rows)))
print("Different groups per label:", {l: len({r["group"] for r in rows if r["label"] == l}) for l in sorted(LABELS)})
print("\n".join(problems) if problems else "No problems found.")
raise SystemExit(bool(problems))
