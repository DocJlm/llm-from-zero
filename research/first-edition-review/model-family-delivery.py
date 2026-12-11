"""Check the change in direct lab downloads and the Triton notice on two local builds."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen

from model_family_archive import HERE, NAME, ROOT, REFERENCE, read
from part17_reader_zip import write

BASE = "/llm-from-zero/"
NOTICE = BASE + "notices/Triton-MIT.txt"
ZIP = "labs/" + NAME + "/" + NAME + ".zip"


class Links(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.hrefs = []
        self.feed(file.read_text(encoding="utf8"))

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.append(dict(attrs).get("href") or "")


def audit(folder, baseline, updated):
    catalog = read(ROOT / "docs/.vitepress/theme/data/catalog.json")
    pages = {"zh-cn/" + p["slug"] + ".html" for p in catalog if p["kind"] == "lab"}
    selected = {"zh-cn/" + r["slug"] + ".html" for r in read(REFERENCE)["runs"]}
    previous, current = ({r["path"]:r for r in data["files"]} for data in (baseline, updated))
    assert all(current[k] == row for k, row in previous.items())
    assert set(current) - set(previous) == {ZIP} and set(current[ZIP]["from_pages"]) == selected
    old_coverage = set().union(*(r["from_pages"] for r in previous.values())) & pages
    assert pages - old_coverage == selected
    commits = read(HERE / "family-downloads-stage.json")
    canonical = (ROOT / "licenses/Triton-MIT.txt").read_bytes()
    assert sha256(canonical).hexdigest() == "92640fb97222fd0a698ff28ce0c3782c172623f8d6c609b557636a80f28fb946"
    builds = []
    for kind, dist, port in [("normal", folder.parent / "normal", 4282), ("pages", folder / "pages", 4283)]:
        base = f"http://127.0.0.1:{port}{BASE}"
        covered = []
        for page in sorted(pages):
            hrefs = Links(dist / page).hrefs
            downloads = [urljoin(base+page, href) for href in hrefs if urlsplit(href).path.endswith(".zip")]
            assert downloads, (kind, page)
            if page in selected:
                assert base + ZIP in downloads, (kind, page)
            covered.append(page)
        for src in ["zh-cn/resources/index.html", "zh-cn/course/12-training-systems/kernel-tiles.html"]:
            assert NOTICE in Links(dist / src).hrefs
        with urlopen(base + "notices/Triton-MIT.txt", timeout=30) as result:
            assert result.status == 200 and result.read() == canonical == (dist / "notices/Triton-MIT.txt").read_bytes()
        builds.append(dict(kind=kind, pages_with_zip=len(covered), triton_bytes=len(canonical)))
    return dict(commit=commits["regular"], before=len(old_coverage), lab_pages=len(pages),
                added_pages=sorted(selected), archives=len(current), builds=builds,
                triton_sha256=sha256(canonical).hexdigest(),
                triton_source="https://raw.githubusercontent.com/triton-lang/triton/c817b9b63d40ead1ed023b7663f5ea14f676f4bc/LICENSE")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("stage_folder", type=Path)
    folder = args.parse_args().stage_folder
    report = audit(folder, read(HERE / "room-budgets-downloads.json"), read(HERE / "family-downloads-downloads.json"))
    write(HERE / "family-downloads-coverage.json", report)
    print(report["before"], report["lab_pages"], report["archives"], report["builds"])
