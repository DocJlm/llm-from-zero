"""Fetch only the pinned MIT binary helper and license; never fetch weights."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen

REVISION = "0e2d0aed29362c8e8f52494baf3e6f99056b214f"
FILES = {
    "encodec/binary.py": "2ee80a45b46f27807ca72f64ed95109424cf87edca348e0c60fc02256a7ada70",
    "LICENSE": "cf9b17822d1fcd4ff32ccbe14183386fb3adf6f2ff92dc184130823f7fc28173",
}


def checked_sources(root: Path) -> dict:
    result = {}
    for name, expected in FILES.items():
        path = root / name
        data = path.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        if actual != expected:
            raise ValueError(f"Source identity mismatch: {path}")
        result[name] = {"bytes": len(data), "sha256": actual}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    for name, expected in FILES.items():
        path = args.out / name
        if path.exists():
            data = path.read_bytes()
            mode = "verified_existing"
        else:
            url = f"https://raw.githubusercontent.com/facebookresearch/encodec/{REVISION}/{name}"
            with urlopen(url, timeout=30) as response:
                data = response.read()
            mode = "downloaded"
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Refusing unexpected bytes: {path}")
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
        print(f"{name}: {mode}")
    checked_sources(args.out)


if __name__ == "__main__":
    main()
