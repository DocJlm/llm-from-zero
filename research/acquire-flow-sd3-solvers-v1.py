"""Acquire primary paper/reference source; acquisition is not reading or execution."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request
import fitz

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/multimodal-flow/sd3-solvers-v1"
OUT = ROOT / "research/manifests/multimodal-flow-sd3-solvers-v1.json"
assert not OUT.exists()
BASE.mkdir(parents=True, exist_ok=True)
report = {"started_at": datetime.now(timezone.utc).isoformat(), "scope": "acquisition only; not reading",
          "files": [], "derived": [], "failures": [], "model_runs": 0,
          "weights_or_datasets_downloaded": 0, "complete": False}


def identity(p):
    b = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def get(url, p):
    assert not p.exists(), p
    p.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-source-research/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        b = response.read()
        final_url = response.url
    p.write_bytes(b)
    return {**identity(p), "url": url, "final_url": final_url, "reading_state": "acquired_not_read"}


try:
    paper = BASE / "sd3-pmlr2024.pdf"
    report["files"].append(get("https://raw.githubusercontent.com/mlresearch/v235/main/assets/esser24a/esser24a.pdf", paper))
    assert paper.read_bytes().startswith(b"%PDF-")
    pdf = fitz.open(paper)
    folder = BASE / "sd3-pmlr2024"
    folder.mkdir()
    texts = []
    for i, page in enumerate(pdf, 1):
        text = page.get_text(sort=True)
        texts.append(text)
        p = folder / f"page-{i:02}.txt"
        p.write_text(text, encoding="utf-8", newline="\n")
        report["derived"].append(identity(p))
        p = folder / f"page-{i:02}.png"
        page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).save(p)
        report["derived"].append(identity(p))
    p = folder / "all.txt"
    p.write_text("\n\f\n".join(texts), encoding="utf-8", newline="\n")
    report["derived"].append(identity(p))
    report["paper_pages"] = len(pdf)
    print(json.dumps({"paper_pages": len(pdf), "paper_bytes": paper.stat().st_size}), flush=True)
    guide = ROOT / ".references/multimodal-flow/rf-guide-v1/guide-v1.pdf"
    assert identity(guide)["sha256"] == "520d9cd0f62856033b5f61c6920b3447c4f33ba349eae718113abb3c5b6d096d"
    report["guide_source"] = identity(guide)
    pdf = fitz.open(guide)
    for i in range(11, 16):
        p = BASE / f"guide-page-{i:02}.png"
        pdf[i-1].get_pixmap(matrix=fitz.Matrix(1.5, 1.5)).save(p)
        report["derived"].append(identity(p))
    repo = "Stability-AI/sd3-ref"
    report["repository"] = repo
    p = BASE / "sd3-commit.json"
    report["derived"].append(get(f"https://api.github.com/repos/{repo}/commits/HEAD", p))
    commit = json.loads(p.read_text())["sha"]
    report["commit"] = commit
    p = BASE / "sd3-tree.json"
    report["derived"].append(get(f"https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1", p))
    tree = {x["path"]: x for x in json.loads(p.read_text())["tree"] if x["type"] == "blob"}
    names = ["README.md", "sd3_infer.py", "sd3_impls.py", "mmdit.py", "requirements.txt"]
    names += [name for name in tree if "license" in name.lower()]
    report["tree_files"] = sorted(tree)
    for name in names:
        p = BASE / "sd3-ref" / name
        item = get(f"https://raw.githubusercontent.com/{repo}/{commit}/{name}", p)
        b = p.read_bytes()
        assert hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() == tree[name]["sha"]
        item.update(upstream_path=name, blob_sha=tree[name]["sha"], lines=len(b.decode("utf-8").splitlines()))
        report["files"].append(item)
    report["complete"] = True
except Exception as exc:
    report["failures"].append({"type": type(exc).__name__, "message": str(exc)})
    raise
finally:
    report["finished_at"] = datetime.now(timezone.utc).isoformat()
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"complete": report["complete"], "files": len(report["files"]),
                      "commit": report.get("commit"), "failures": report["failures"]}), flush=True)
