"""Snapshot selected official fixed-commit sources and inspect the formal supplement."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import zipfile
import io
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/ties-primary"
COMMIT = "44e7891fc84f3de7e4caa52664cd864ca3715e91"
FILES = ["README.md", "LICENSE.txt", "requirements.txt", "configs/ia3_base.json", "configs/ia3_base_fs.json",
         "configs/t5_base.json", "configs/t5_large.json", "src/ties_merging.py", "src/utils/merge_utils.py",
         "src/model/merge.py", "src/ties_minimal.ipynb", "src/data/dataset_mixtures.py"]


def sha(body):
    return hashlib.sha256(body).hexdigest()


def main():
    tree = subprocess.check_output(["git", "-C", str(BASE/"code"), "ls-tree", "-r", COMMIT], text=True, encoding="utf-8")
    blobs = {line.split("\t")[1]: line.split()[2] for line in tree.splitlines()}
    entries = []
    for name in FILES:
        target = BASE/"fixed-code"/COMMIT/name
        target.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://raw.githubusercontent.com/prateeky2806/ties-merging/{COMMIT}/{name}"
        if not target.exists():
            subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location", "--max-time", "60",
                            url, "--output", str(target)], check=True)
        body = target.read_bytes()
        blob = hashlib.sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()
        assert blob == blobs[name], (name, blob, blobs[name])
        entries.append({"repository_file": name, "path": target.relative_to(ROOT).as_posix(), "url": url,
                        "sha256": sha(body), "git_blob_sha1": blob, "bytes": len(body),
                        "lines": len(body.decode("utf-8").splitlines()), "status": "acquired_not_read"})
    archive = BASE/"neurips-2023/supplement.zip"
    z = zipfile.ZipFile(archive)
    inventory = [{"path": i.filename, "bytes": i.file_size, "compressed_bytes": i.compress_size} for i in z.infolist()]
    pdf = z.read("ties/ties.pdf")
    reader = PdfReader(io.BytesIO(pdf))
    formal = PdfReader(BASE/"neurips-2023/source.pdf")
    # Archive may include another manuscript; keep its exact bytes and map pages.
    target = BASE/"supplement/source.pdf"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        assert target.read_bytes() == pdf
    else:
        target.write_bytes(pdf)
    formal_text = ["".join(p.extract_text(extraction_mode="plain").split()) for p in formal.pages]
    mapping = []
    for index, page in enumerate(reader.pages, 1):
        text = page.extract_text(extraction_mode="plain")
        tpath = target.parent/f"page-{index:03d}-plain.txt"
        tpath.write_text(text, encoding="utf-8")
        normalized = "".join(text.split())
        matches = [j+1 for j,t in enumerate(formal_text) if t == normalized]
        mapping.append({"supplement_page": index, "formal_matching_pages": matches, "text_sha256": sha(tpath.read_bytes())})
    comparisons = []
    for name in FILES:
        entry = "ties/code/"+name
        if entry in z.namelist():
            body = z.read(entry)
            mainbody = (BASE/"fixed-code"/COMMIT/name).read_bytes()
            comparisons.append({"repository_file": name, "zip_sha256": sha(body), "same_as_fixed_commit": body == mainbody})
    manifest = {"schema": "ties-primary-code-acquisition-v1", "utc": datetime.now(timezone.utc).isoformat(),
                "repository": "prateeky2806/ties-merging", "commit": COMMIT, "files": entries,
                "supplement_archive": {"path": archive.relative_to(ROOT).as_posix(), "sha256": sha(archive.read_bytes()),
                                       "inventory": inventory, "pdf_pages": len(reader.pages), "pdf_sha256": sha(pdf),
                                       "page_mapping": mapping, "selected_code_comparison": comparisons},
                "status": "acquired_only_not_read",
                "failed_attempts": ["Bundled urllib TLS certificate failure after arXiv files saved; switched to Windows curl Schannel without TLS bypass.",
                                    "Partial clone ls-tree worked, lazy checkout blobs failed; fixed raw files fetched and checked against git tree blob SHA."]}
    out = ROOT/"research/manifests/ties-primary-code-acquisition.json"
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2); f.write("\n")
    print(json.dumps({"commit": COMMIT, "selected": [(r["repository_file"],r["lines"]) for r in entries],
                      "supplement_pages": len(reader.pages), "mapping": mapping, "code_comparison": comparisons}, ensure_ascii=False))


if __name__ == "__main__":
    main()
