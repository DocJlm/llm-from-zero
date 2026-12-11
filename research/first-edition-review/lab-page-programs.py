"""Locate tracked Python files named in lab pages in the ZIPs linked by those pages."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, digest, read, write
from hashlib import sha256


def inspect(inventory):
    pages = [p for p in read(ROOT / "docs/.vitepress/theme/data/catalog.json") if p["kind"] == "lab"]
    tracked = {p.decode() for p in subprocess.check_output(["git", "ls-files", "-z", "--", "labs"],
                                                          cwd=ROOT).split(b"\0") if p}
    links = defaultdict(list)
    for row in inventory["files"]:
        for page in row["from_pages"]:
            links[page].append(row["path"])
    entries = []
    wanted = defaultdict(set)
    identities = {}
    for page in pages:
        source = Path(page["code"])
        folder = source.parent if source.suffix else source
        content = (ROOT / "docs/zh-cn" / (page["slug"] + ".md")).read_text("utf8").replace("\\", "/")
        paths = set(re.findall(r"\blabs/[\w./-]+\.py\b", content))
        for name in re.findall(r"(?:\bpython(?:3(?:\.\d+)?)?(?:\.exe)?)[ \t]+(?:(?:-B|-I|-u|-X\s+utf8)\s+)*([\w.-]+\.py)\b", content, re.I):
            paths.add((folder / name).as_posix())
        if source.suffix == ".py":
            paths.add(source.as_posix())
        paths &= tracked
        archives = links["zh-cn/" + page["slug"] + ".html"]
        assert archives
        for path in paths:
            if path not in identities:
                identities[path] = ((ROOT/path).stat().st_size, digest(ROOT/path))
        for archive in archives:
            wanted[archive].update(paths)
        entries.append(dict(page=page["slug"], archives=archives, paths=sorted(paths)))
    matches = defaultdict(list)
    for archive, paths in wanted.items():
        sizes = {identities[path][0] for path in paths}
        with ZipFile(ROOT / "docs/public" / archive) as z:
            for member in z.infolist():
                if member.filename.endswith(".py") and member.file_size in sizes:
                    h = sha256(z.read(member)).hexdigest()
                    matches[(archive, h)].append(member.filename)
    misses = {}
    for entry in entries:
        locations = {}
        for path in entry.pop("paths"):
            sha = identities[path][1]
            located = {a: matches[a,sha] for a in entry["archives"] if (a,sha) in matches}
            locations[path] = dict(sha256=sha, locations=located)
            if not located:
                misses.setdefault(entry["page"], []).append(path)
        entry["programs"] = locations
    return dict(pages=len(pages), tracked_programs=len(identities), missing=misses,
                pages_without_matched_path=[e["page"] for e in entries if not e["programs"]],
                scope="Compared file bytes for tracked labs/...py references and simple python filename.py commands matched in Markdown. Top-level .py members of directly linked ZIPs only. Excludes transitive imports, external dependencies and nested archives.",
                entries=entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=HERE / "family-downloads-downloads.json")
    parser.add_argument("--output", type=Path, default=HERE / "family-downloads-programs.json")
    args = parser.parse_args()
    result = inspect(read(args.inventory))
    write(args.output, result)
    print(result["pages"], result["tracked_programs"], result["pages_without_matched_path"], result["missing"])
