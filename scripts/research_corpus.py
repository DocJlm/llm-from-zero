"""Acquire pinned public teaching sources. Downloading NEVER marks a source read."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".md", ".mdx", ".ipynb", ".rst", ".qmd", ".py"}
SITE = {".vue", ".ts", ".js", ".css", ".scss", ".json", ".yml", ".yaml", ".mjs", ".html", ".svg"}

def api(path):
    result = subprocess.run(["gh", "api", path], capture_output=True, encoding="utf-8", check=True)
    return json.loads(result.stdout)

def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def fetch_repo(name, site=False):
    owner, repo = name.split("/") if "/" in name else ("datawhalechina", name)
    manifest_path = ROOT / "research" / "manifests" / f"{owner}--{repo}.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        meta = api(f"repos/{owner}/{repo}")
        head = api(f"repos/{owner}/{repo}/commits/{meta['default_branch']}")["sha"]
        tree = api(f"repos/{owner}/{repo}/git/trees/{head}?recursive=1")
        if tree.get("truncated"):
            raise RuntimeError(f"Incomplete GitHub tree for {name}; do not accept as a complete inventory")
        manifest = {
            "repository": f"{owner}/{repo}", "commit": head,
            "default_branch": meta["default_branch"], "description": meta["description"],
            "snapshot_date": "2026-09-19", "tree_complete": True,
            "license_reported": (meta.get("license") or {}).get("spdx_id"),
            "files": [{"path": x["path"], "blob_sha": x["sha"], "bytes": x.get("size", 0),
                       "download_state": "not_requested", "reading_state": "unread"}
                      for x in tree["tree"] if x["type"] == "blob"]}
        dump(manifest_path, manifest)
    dest = ROOT / ".references" / owner / repo
    extensions = TEXT | (SITE if site else set())
    wanted = [x for x in manifest["files"] if Path(x["path"]).suffix.lower() in extensions
              or Path(x["path"]).name in {"LICENSE", "LICENSE.txt", "LICENSE.md", "COPYING"}]
    errors = []
    def download(item):
        target = dest.joinpath(*item["path"].split("/"))
        if target.exists() and item.get("download_state") == "downloaded":
            return
        url = f"https://raw.githubusercontent.com/{owner}/{repo}/{manifest['commit']}/{urllib.parse.quote(item['path'])}"
        for attempt in range(3):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-source-research/1.0"})
                with urllib.request.urlopen(request, timeout=60) as response:
                    data = response.read()
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                item.update(download_state="downloaded", sha256=hashlib.sha256(data).hexdigest())
                item.pop("download_error", None)
                return
            except Exception as exc:
                if attempt < 2:
                    time.sleep(attempt + 1)
                else:
                    item.update(download_state="failed", download_error=str(exc))
                    errors.append(item["path"])
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(download, wanted))
    dump(manifest_path, manifest)
    print(json.dumps({"repository": manifest["repository"], "commit": manifest["commit"],
                      "inventory_files": len(manifest["files"]), "selected_files": len(wanted),
                      "downloaded": sum(x["download_state"] == "downloaded" for x in wanted),
                      "failed": errors, "reading_state": "unread"}, ensure_ascii=False), flush=True)

def render_file(filename):
    path = Path(filename)
    if path.suffix == ".ipynb":
        nb = json.loads(path.read_text(encoding="utf-8-sig"))
        for i, cell in enumerate(nb.get("cells", [])):
            if cell["cell_type"] in {"markdown", "code", "raw"}:
                print(f"\n[Cell {i}: {cell['cell_type']}]\n{''.join(cell.get('source', []))}")
    else:
        print(path.read_text(encoding="utf-8-sig"))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch")
    fetch.add_argument("repositories", nargs="+")
    fetch.add_argument("--site", action="store_true")
    render = sub.add_parser("render")
    render.add_argument("filename")
    args = parser.parse_args()
    if args.command == "fetch":
        for name in args.repositories:
            fetch_repo(name, args.site)
    else:
        render_file(args.filename)
