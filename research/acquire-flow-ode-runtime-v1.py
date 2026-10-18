"""Freeze a source-only ODE runtime for bounded CPU examples, without installing globally."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/multimodal-flow/sd3-solvers-v1"
OUT = ROOT / "research/manifests/multimodal-flow-ode-runtime-v1.json"
assert not OUT.exists()
report = {"started_at": datetime.now(timezone.utc).isoformat(), "repository": "rtqichen/torchdiffeq",
          "scope": "acquisition only; no reading or execution credit", "files": [], "metadata": [],
          "failures": [], "complete": False, "model_runs": 0}


def get(url, p):
    assert not p.exists()
    p.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-source-research/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        data, final_url = response.read(), response.url
    p.write_bytes(data)
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "url": url, "final_url": final_url,
            "reading_state": "acquired_not_read"}


try:
    repo = report["repository"]
    p = BASE / "ode-commit.json"
    report["metadata"].append(get(f"https://api.github.com/repos/{repo}/commits/HEAD", p))
    commit = report["commit"] = json.loads(p.read_text())["sha"]
    p = BASE / "ode-tree.json"
    report["metadata"].append(get(f"https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1", p))
    tree = {x["path"]: x for x in json.loads(p.read_text())["tree"] if x["type"] == "blob"}
    selected = ["README.md", "FURTHER_DOCUMENTATION.md", "LICENSE", "setup.py"]
    selected += sorted(p for p in tree if p.startswith("torchdiffeq/") and p.endswith(".py"))
    for name in selected:
        p = BASE / "torchdiffeq-src" / name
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
