"""Create plain, page-separated reading views and render selected formula pages."""
import json
from pathlib import Path
import shutil
import subprocess

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-sparse-sources"
records = []
for stem in ["robertson-zaragoza-2009", "iir-ch11"]:
    reader = PdfReader(BASE / (stem + ".pdf"))
    folder = BASE / "pdf-plain" / stem
    folder.mkdir(parents=True, exist_ok=False)
    selected = []
    for number, page in enumerate(reader.pages, 1):
        text = page.extract_text(extraction_mode="plain")
        (folder / f"p{number:03}.txt").write_bytes((text + "\n").encode("utf-8"))
        if "Okapi BM25:" in text or "The Eliteness Model and BM25" in text or number <= 3:
            selected.append({"pdf_page": number, "head": text[:220], "characters": len(text)})
    records.append({"pdf": stem, "text_pages": len(reader.pages), "locator_matches": selected})
render_dir = BASE / "rendered"
render_dir.mkdir(exist_ok=True)
renderer = shutil.which("pdftoppm")
assert renderer
command = [renderer, "-f", "22", "-l", "30", "-scale-to", "1400", "-png",
           str(BASE / "robertson-zaragoza-2009.pdf"), str(render_dir / "prf")]
proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
record = {"documents": records, "render_command": command, "render_exit_code": proc.returncode,
          "render_stdout": proc.stdout, "render_stderr": proc.stderr,
          "status": "prepared_views_not_read"}
(BASE / "prepared-reading-v1.json").write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps(record, ensure_ascii=False, indent=2))
raise SystemExit(proc.returncode)
