"""Fetch four hash-pinned public frontend files; no model weights or installation."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import urllib.request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Destination upstream source root")
    args = parser.parse_args()
    source = Path(__file__).with_name("whisper_frontend_probe.py")
    tree = ast.parse(source.read_text(encoding="utf-8"))
    hashes = next(ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SOURCE_HASHES" for t in node.targets))
    commit = "31243bad24cc746f07d4c8bfdd2d974872cb1803"
    rows = []
    for relative, expected in hashes.items():
        path = args.out / relative
        if path.exists():
            data = path.read_bytes()
            state = "verified_existing"
        else:
            url = "https://raw.githubusercontent.com/openai/whisper/" + commit + "/" + relative
            request = urllib.request.Request(url, headers={"User-Agent": "llm-from-zero-lab104"})
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read()
            state = "downloaded"
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("SHA mismatch; refusing to write or execute: " + relative)
        if state == "downloaded":
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
        rows.append({"path": relative, "state": state, "bytes": len(data), "sha256": expected})
    print(json.dumps({"commit": commit, "files": rows, "weights_downloaded": False}))


if __name__ == "__main__":
    main()
