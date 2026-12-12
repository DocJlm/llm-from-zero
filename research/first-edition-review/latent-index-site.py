"""Review the reader paths for the nine-document experiment in both website builds."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

STEM = "latent-index"
ZIP = "labs/latent-index/latent-index.zip"
PORTS = (4296, 4297)


def verify(folder):
    review = import_module("zip-checksums-review")
    review.STEM = STEM
    review.check(folder, PORTS)
    verified = read(review.receipt("verified"))
    downloads = read(review.receipt("downloads"))
    previous = read(HERE / "zip-checksums-downloads.json")
    archives = {item["path"]:item for item in downloads["files"]}
    assert all(archives[row["path"]] == row for row in previous["files"])
    assert len(archives) == previous["archives"] + 1 and not downloads["missing"]
    assert archives[ZIP]["from_pages"] == ["zh-cn/labs/latent-index.html"]
    assert archives[ZIP]["sha256"] == digest(ROOT / "docs/public" / ZIP)
    assert verified["content_commit"] == read(review.receipt("test"))["commit"]
    assert verified["content_commit"] == read(review.receipt("assets"))["commit"]

    inventories = []
    panels = []
    for dist in (folder.parent / "normal", folder / "pages"):
        inventories.append(import_module("context-routes").check(dist))
        panels.append(import_module("exercise-entries").audit(dist))
        for section in ("papers", "labs"):
            html = (dist / "zh-cn" / section / "latent-index.html").read_text("utf-8")
            assert "katex-error" not in html
    assert inventories[0] == inventories[1] and not inventories[0]["missing"]
    assert panels[0] == panels[1] and not panels[0]["without_panels"]
    write(review.receipt("routes"), inventories[0])
    write(review.receipt("entries"), panels[0])

    programs = read(review.receipt("programs"))
    assert not programs["missing"] and not programs["pages_without_matched_path"]
    entry, = [item for item in programs["entries"] if item["page"] == "labs/latent-index"]
    assert len(entry["programs"]) == 2
    assert all(ZIP in item["locations"] for item in entry["programs"].values())
    search = read(review.receipt("search"))
    assert search["commit"] == verified["content_commit"]
    assert search["total"] == search["identicalHitSets"] == 680
    assert len([row for row in search["targets"] if "/latent-index#" in row["first"]]) == 4
    replay = read(review.receipt("replay"))
    assert replay["reader_sha256"] == digest(HERE / "latent-index-reader.js")
    assert len(replay["trace"]["visits"]) == 6 and not replay["trace"]["errors"]
    assert len(replay["archives"]) == len(PORTS)
    assert all(row["archive_sha256"] == archives[ZIP]["sha256"] for row in replay["archives"])
    print(inventories[0]["reached"], inventories[0]["edges"], programs["tracked_programs"],
          search["first16Identical"], len(replay["trace"]["visits"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    verify(Path(sys.argv[1]).resolve(strict=True))
