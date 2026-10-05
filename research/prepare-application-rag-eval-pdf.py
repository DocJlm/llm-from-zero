"""Extract and render the nine-page official RAGAs PDF for actual reading."""
import os as _book_tool_os
from pathlib import Path
import hashlib
import json
import subprocess
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / ".references/application-rag-eval-sources"
source = HERE / "ragas-2024.eacl-demo.16.pdf"
output = HERE / "ragas-pages"
output.mkdir(exist_ok=False)
reader = PdfReader(source)
assert len(reader.pages) == 9
for i, page in enumerate(reader.pages, 1):
    (output / f"page-{i:02}.txt").write_bytes(page.extract_text().encode("utf-8"))
poppler = Path((_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe'))
command = [str(poppler), "-r", "120", "-png", str(source), str(output / "page")]
run = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
assert run.returncode == 0, run.stderr
files = [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size,
          "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(output.iterdir())]
record = {"source": {"path": source.relative_to(ROOT).as_posix(), "bytes": source.stat().st_size,
                     "sha256": hashlib.sha256(source.read_bytes()).hexdigest()},
          "pages": 9, "files": files, "command": command, "exit_code": run.returncode,
          "status": "prepared_for_reading_not_yet_read"}
with (HERE / "pdf-preparation-v1.json").open("xb") as stream:
    stream.write((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"pages": 9, "files": len(files), "exit_code": run.returncode}))
