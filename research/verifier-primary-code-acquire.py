"""Acquire the fixed GSM8K illustrative code; never import or execute it."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "3101c7d5072418e28b9008a6636bde82a006892c"
BASE = ROOT / ".references/testtime-primary/grade-school-math"
OUT = ROOT / "research/manifests/verifier-primary-code-acquisition.json"
FILES = ["README.md", "LICENSE", "setup.py", *[
    f"grade_school_math/{name}" for name in
    ("dataset.py", "calculator.py", "train.py", "sample.py", "view_model_solutions.py",
     "data/train.jsonl", "data/test.jsonl")]]


def fetch(name):
    url = f"https://raw.githubusercontent.com/openai/grade-school-math/{COMMIT}/{name}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=40) as response:
        data = response.read()
    path = BASE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(data)
    row = {"url": url, "path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
           "sha256": hashlib.sha256(data).hexdigest(), "reading_state": "acquired-not-read"}
    if name.endswith(".jsonl"):
        items = [json.loads(line) for line in data.decode("utf-8").splitlines() if line]
        row.update(row_count=len(items), keys=sorted(set().union(*(x.keys() for x in items))),
                   reading_state="structural-count-only-not-full-dataset-reading")
    return row


def main():
    if OUT.exists() or BASE.exists():
        raise FileExistsError("Existing acquisition must not be overwritten")
    BASE.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(fetch, FILES))
    result = {"created_utc": datetime.now(timezone.utc).isoformat(), "commit": COMMIT,
              "note": "Code is illustrative per upstream README; not the paper training pipeline.",
              "records": records}
    with OUT.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
