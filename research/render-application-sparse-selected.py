"""Render only additionally selected primary pages; no reading-status changes."""
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-sparse-sources"
renderer = shutil.which("pdftoppm")
assert renderer
records = []
for stem, first, last, prefix in [
    ("robertson-zaragoza-2009", 15, 19, "prf"),
    ("robertson-zaragoza-2009", 31, 31, "prf"),
    ("iir-ch11", 14, 16, "iir"),
]:
    command = [renderer, "-f", str(first), "-l", str(last), "-scale-to", "1400", "-png",
               str(BASE / (stem + ".pdf")), str(BASE / "rendered" / prefix)]
    proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    records.append({"pdf": stem, "pdf_pages": [first, last], "exit_code": proc.returncode,
                    "stdout": proc.stdout, "stderr": proc.stderr})
    if proc.returncode:
        break
with (BASE / "render-selected-v2.json").open("xb") as stream:
    stream.write((json.dumps(records, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(records, ensure_ascii=False, indent=2))
