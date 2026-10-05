"""Download selected original-author source at the metadata-pinned revisions.

No imported upstream code, model request, package installation, or experiment.
The raw GitHub API metadata in .references was acquired separately.
"""
from pathlib import Path
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-agent-control-code"
SELECTION = {
    "ysymyth/ReAct": [
        "README.md", "LICENSE", "hotpotqa.ipynb", "wikienv.py", "wrappers.py",
        "prompts/prompts_naive.json",
    ],
    "noahshinn/reflexion": [
        "README.md", "LICENSE", "hotpotqa_runs/agents.py", "hotpotqa_runs/environment.py",
        "hotpotqa_runs/llm.py", "hotpotqa_runs/util.py", "hotpotqa_runs/prompts.py",
        "hotpotqa_runs/notebooks/ReactQA.ipynb", "programming_runs/reflexion.py",
        "programming_runs/generators/py_generate.py",
        "alfworld_runs/main.py", "alfworld_runs/alfworld_trial.py",
        "alfworld_runs/env_history.py", "alfworld_runs/generate_reflections.py",
    ],
}


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def main():
    repositories = []
    for repo, files in SELECTION.items():
        folder = BASE / repo.replace("/", "--")
        meta = json.loads((folder / "repository.json").read_bytes())
        head = json.loads((folder / "head.json").read_bytes())
        tree = json.loads((folder / "tree.json").read_bytes())
        assert meta["full_name"] == repo and not meta["fork"] and not tree["truncated"]
        blobs = {f["path"]: f for f in tree["tree"] if f["type"] == "blob"}
        revision = head["sha"]
        records = []
        for name in files:
            expected = blobs[name]
            path = folder / name
            url = f"https://raw.githubusercontent.com/{repo}/{revision}/{name}"
            if not path.exists():
                req = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-source-research"})
                with urllib.request.urlopen(req, timeout=40) as response:
                    data = response.read()
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            data = path.read_bytes()
            blob_sha = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            assert len(data) == expected["size"] and blob_sha == expected["sha"], name
            records.append({**identity(path), "upstream_path": name, "url": url,
                            "git_blob_sha1": blob_sha, "status": "acquired_not_yet_read"})
        repositories.append({
            "repository": repo, "github_id": meta["id"], "revision": revision,
            "default_branch": meta["default_branch"], "committed_at": head["commit"]["committer"]["date"],
            "snapshot_date": "2026-10-06", "license_reported": meta["license"]["spdx_id"],
            "scope": "Selected files at the retrieved repository revision; not asserted to be the paper-publication commit.",
            "metadata": [identity(folder / name) for name in ["repository.json", "head.json", "tree.json"]],
            "files": records,
        })
    result = {"schema_version": "agent-control-code-acquisition-v1", "repositories": repositories,
              "execution": "Download and hash verification only; no upstream code executed.",
              "identity_note": "Reflexion old paper URL noahshinn024/reflexion returned404; noahshinn/reflexion is non-fork and README explicitly identifies paper/authors/arXiv2303.11366. No account-rename history inferred."}
    output = ROOT / "research/manifests/application-agent-control-code-acquisition.json"
    with output.open("xb") as stream:
        stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({"repositories": len(repositories),
                      "files": sum(len(r["files"]) for r in repositories), "executed_upstream": False}))


if __name__ == "__main__":
    main()
