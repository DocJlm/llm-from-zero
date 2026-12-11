"""Compare the served notices and model configs against their pinned upstream files."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from importlib import import_module
import json
from urllib.request import urlopen

from model_family_archive import NAME
from part17_reader_zip import HERE, write

replay = import_module("model-family-replay")


def compare(pair):
    url, published = pair
    with urlopen(url, timeout=45) as response:
        assert response.status == 200, url
        assert response.read() == published, url
    return dict(url=url, bytes=len(published), sha256=replay.fingerprint(published))


def verify(base):
    root = base.rstrip("/") + "/"
    archive = replay.fetch(root + f"labs/{NAME}/{NAME}.zip")
    files = replay.check_package(archive)
    folder = "labs/24-qwen3/"
    configs = json.loads(files[folder + "sources.json"])["configs"]
    licenses = json.loads(files[folder + "license-sources.json"])["sources"]
    tasks = [(c["url"], files[folder + c["file"]]) for c in configs]
    tasks.extend((c["url"], files[folder+c["local_license"]]) for c in licenses)
    tasks.append(("https://raw.githubusercontent.com/triton-lang/triton/c817b9b63d40ead1ed023b7663f5ea14f676f4bc/LICENSE",
                  replay.fetch(root + "notices/Triton-MIT.txt")))
    with ThreadPoolExecutor(max_workers=3) as pool:
        checked = list(pool.map(compare, tasks))
    return dict(checked_at=datetime.now(timezone.utc).isoformat(), archive_sha256=replay.fingerprint(archive),
                served_from=base, pinned_files=checked)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("site")
    report = verify(args.parse_args().site)
    write(HERE / "family-downloads-sources.json", report)
    print(len(report["pinned_files"]), report["checked_at"])
