"""Read-only inventory check for a specific GitHub release draft. Does not publish or change visibility."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess

import site_release as site
from prepare import tree


def fetch(route):
    # Keep authentication with GitHub CLI. Do not store or echo the response body.
    result = subprocess.run(["gh", "api", "--hostname", "github.com", "--method", "GET",
                             f"repos/{site.REPO}/{route}"], capture_output=True, timeout=90)
    site.need(result.returncode == 0, "GitHub CLI could not read the draft or its asset list")
    return json.loads(result.stdout)


def local_inventory(package, transport, expected):
    receipt = json.loads((package/"receipt.json").read_bytes())
    tag, commit = receipt["tag"], receipt["commit"]
    site.public_tag(tag)
    name = site.archive_name(commit)
    site.need(receipt["package"] == name and receipt["rehearsal"] is False
              and receipt["uploaded"] is False and receipt["records"]["version"] == "reader",
              "Choose a prepared final reader package")
    site.need(site.valid_hash(expected) and expected == receipt["gzip_sha256"],
              "Use the independently reviewed SHA-256")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=site.ROOT, text=True).strip()
    site.need(head == commit and site.digest(Path(site.__file__)) == receipt["consumer"],
              "Select the reviewed reader checkout and checker")
    replay = json.loads(transport.read_bytes())
    site.need(replay["prepared"] == receipt and replay["read_back"] == receipt["tree_deployed"]
              and replay["uploaded"] is False, "Different local transport check")
    spec = site.contract()
    files = {key:(row["bytes"], row["sha256"]) for key,row in spec["release"].items()}
    site.need(tree(files) == receipt["trees"]["release"], "Different release asset inventory")
    archive = package/name
    site.need(archive.stat().st_size == receipt["gzip_bytes"] and site.digest(archive) == expected,
              "Local archive differs from the reviewed bytes")
    return receipt, spec


def check_draft(package, transport, release_id, expected):
    site.need(type(release_id) is int and release_id > 0, "Choose a numeric draft ID")
    receipt, spec = local_inventory(package, transport, expected)
    commit, tag = receipt["commit"], receipt["tag"]
    info = fetch(f"releases/{release_id}")
    site.need(info.get("id") == release_id and info.get("draft") is True and info.get("prerelease") is False
              and info.get("tag_name") == tag, "Wrong draft, tag or prerelease status")
    embedded = site.verified_uploads(commit, expected, spec, info.get("assets"))
    uploaded = site.listed_assets(release_id, len(embedded), fetch)
    listed = site.verified_uploads(commit, expected, spec, uploaded)
    site.same_uploads(embedded, listed)
    site.need(listed[receipt["package"]]["size"] == receipt["gzip_bytes"], "Draft site size mismatch")
    return dict(scope="draft metadata only", release_id=release_id, tag=tag,
                reviewed_source=commit, uploads=len(listed), bytes=sum(row["size"] for row in listed.values()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--id", required=True, type=int, help="Numeric release ID of the existing draft")
    parser.add_argument("--reviewed-sha256", required=True, help="From the independent local review")
    parser.add_argument("--transport", type=Path, help="Default: transport.json in the package directory")
    args = parser.parse_args()
    report = check_draft(args.package, args.transport or args.package/"transport.json",
                         args.id, args.reviewed_sha256)
    print(json.dumps(report, indent=2))
