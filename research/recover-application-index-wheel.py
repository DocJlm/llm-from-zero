"""Verify and extract already-downloaded wheel bytes after a text-decoding error."""
import hashlib
import io
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".references/application-index-sources"
metadata = json.loads((OUT / "markdown-it-py-4.2.0-metadata.json").read_text(encoding="utf-8"))
artifact = next(item for item in metadata["urls"] if item["filename"].endswith(".whl"))
records = json.loads((OUT / "acquisition.json").read_text(encoding="utf-8"))
record = next(item for item in records if item["id"] == "markdown-it-py-4.2.0-wheel")
raw = (ROOT / record["path"]).read_bytes()
assert hashlib.sha256(raw).hexdigest() == artifact["digests"]["sha256"] == record["sha256"]
actual_path = OUT / artifact["filename"]
with actual_path.open("xb") as stream:
    stream.write(raw)
destination = (OUT / "parser-source").resolve()
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    for item in archive.infolist():
        target = (destination / item.filename).resolve()
        if not target.is_relative_to(destination):
            raise ValueError("archive path escapes destination")
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(archive.read(item))
record["acquisition_processing_error"] = record.pop("error")
record.update({"verified_pypi_sha256": True, "recovered_from_downloaded_bytes": True,
               "wheel_path": actual_path.relative_to(ROOT).as_posix(),
               "extracted_path": destination.relative_to(ROOT).as_posix()})
(OUT / "acquisition.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: record[key] for key in ("sha256", "verified_pypi_sha256", "wheel_path", "extracted_path")}))
