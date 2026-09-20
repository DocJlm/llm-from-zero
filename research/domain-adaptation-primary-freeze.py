"""Freeze/verify this bounded research packet and saved primary-source identities."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "research/reading/domain-adaptation-primary-freeze.json"


def identify(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def verify_entry(entry):
    actual = identify(ROOT / entry["path"])
    assert actual == {key: entry[key] for key in ["path", "bytes", "sha256"]}, entry["path"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        packet = json.loads(FREEZE.read_text(encoding="utf-8"))
    else:
        if FREEZE.exists():
            raise SystemExit("Existing freeze: use --verify; will not overwrite")
        artifacts = sorted(set(ROOT.glob("research/domain-adaptation-primary-*")) |
                           set(ROOT.glob("research/manifests/domain-adaptation-primary-*")) |
                           set(ROOT.glob("research/reading/domain-adaptation-primary-*")))
        artifacts = [p for p in artifacts if p.is_file() and p != FREEZE]
        acquisition = json.loads((ROOT / "research/manifests/domain-adaptation-primary-acquisition.json").read_text(encoding="utf-8"))
        saved = [acquisition["paper"]["pdf"], acquisition["repo"]["tree"]]
        for page in acquisition["paper"]["pages"]:
            saved.extend([page["text"], page["image"]])
        for slug in ["source", "tpu"]:
            source = json.loads((ROOT / f"research/manifests/domain-adaptation-primary-{slug}-acquisition.json").read_text(encoding="utf-8"))
            saved.extend(source["files"])
        unique = {row["path"]: {key: row[key] for key in ["path", "bytes", "sha256"]} for row in saved}
        packet = {"schema": "domain-adaptation-primary-freeze-v1", "date": "2026-09-20",
                  "scope": "19-page ACL primary reading, 28 selected official files, arithmetic and evidence; no docs/labs or training.",
                  "artifacts": [identify(p) for p in artifacts],
                  "sources": [unique[key] for key in sorted(unique)]}
        for entry in packet["artifacts"] + packet["sources"]:
            verify_entry(entry)
        with FREEZE.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(packet, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    for entry in packet["artifacts"] + packet["sources"]:
        verify_entry(entry)
    print(json.dumps({"status": "verified" if args.verify else "created_and_verified",
                      "artifacts": len(packet["artifacts"]), "sources": len(packet["sources"]),
                      "freeze_sha256": hashlib.sha256(FREEZE.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
