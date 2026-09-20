"""Inventory the fixed GAE author-code snapshot; do not execute upstream code.

This local metadata-only script writes one new manifest and refuses overwrite.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile


COMMIT = "50cdfdf375e69d86e3db6eb2ad0218ea6aebf371"
GIST_REVISION = "db87deed55ef0eff268b09218c3ce03e16be5ace"
REPO = "https://github.com/joschu/modular_rl"
GIST = "https://gist.github.com/joschu/e42a050b1eb5cfbb1fdc667c3450467a"
SCOPES = {
    "README.md": {"status": "full_text_read", "read_lines": [[1, 37]], "observation": "References GAE and describes TRPO/PPO with neural value functions; does not claim to be original paper experiment code."},
    "run_pg.py": {"status": "full_text_read", "read_lines": [[1, 67]], "observation": "Resolves timestep_limit from env.spec, constructs agent, and calls run_policy_gradient_algorithm; not executed."},
    "modular_rl/core.py": {"status": "selected_ranges_read", "read_lines": [[1, 185], [393, 440], [494, 522]], "observation": "GAE, trajectory boundary, old-value timing, finite reward-to-go target, mixed regression target and L-BFGS call read; policy/distribution classes and remaining utilities not reviewed."},
    "modular_rl/trpo.py": {"status": "selected_range_read", "read_lines": [[1, 107]], "observation": "Reads stored standardized advantages into policy surrogate; line-search implementation after line 107 is outside this review."},
    "modular_rl/agentzoo.py": {"status": "selected_ranges_read", "read_lines": [[1, 50], [72, 121]], "observation": "TrpoAgent binds baseline and updater; value regression mixfrac=0.1; last PPO agents and deterministic-network builder not reviewed."},
    "modular_rl/misc_utils.py": {"status": "selected_range_read", "read_lines": [[1, 27]], "observation": "discount implements finite reversed discounted sum using scipy.signal.lfilter; other utilities not reviewed."},
    "modular_rl/filtered_env.py": {"status": "full_text_read", "read_lines": [[1, 27]], "observation": "Filter wrapper forwards done unchanged; not instantiated in the reviewed run_pg.py call path. Does not establish Gym wrapper semantics."},
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_record(path, url, status, **extra):
    data = path.read_bytes()
    return {
        "local_path": path.as_posix(),
        "source_url": url,
        "bytes": len(data),
        "sha256": digest(data),
        "filesystem_mtime_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
        "status": status,
        **extra,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="New manifest JSON path")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Refusing existing output: {args.output}")
    root = Path(".references/gae-primary/code")
    archive_name = f"modular_rl-{COMMIT}.zip"
    archive = root / archive_name
    snapshot_dir = root / f"modular_rl-{COMMIT}"
    records = [file_record(archive, f"https://codeload.github.com/joschu/modular_rl/zip/{COMMIT}", "downloaded_complete_source_archive_not_full_read")]
    members = []
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            if item.is_dir():
                continue
            data = bundle.read(item.filename)
            name = item.filename.split("/", 1)[1]
            member = {"path": name, "bytes": len(data), "sha256": digest(data)}
            if name in SCOPES:
                assert (snapshot_dir / name).read_bytes() == data
                member.update(SCOPES[name])
                records.append(file_record(snapshot_dir / name, f"{REPO}/blob/{COMMIT}/{name}", SCOPES[name]["status"], read_lines=SCOPES[name]["read_lines"], total_lines=len(data.splitlines()), observation=SCOPES[name]["observation"]))
            else:
                member["status"] = "archive_inventory_only_not_read"
            members.append(member)
    metadata = [
        (f"author-trpo-gae-writeup-{GIST_REVISION}.md", f"https://gist.githubusercontent.com/joschu/e42a050b1eb5cfbb1fdc667c3450467a/raw/{GIST_REVISION}/1-trpo-gae-v0-writeup.md", "full_author_writeup_read"),
        ("modular_rl-50cdfdf-commit.patch", f"{REPO}/commit/{COMMIT}.patch", "commit_header_read_for_identity_and_date_not_cem_review"),
        ("gae-paper-supplement.html", "https://sites.google.com/site/gaepapersupp/", "retrieved_google_signin_page_not_supplementary_content"),
        ("gae-paper-supplement-extracted.txt", "local HTMLParser text extraction of gae-paper-supplement.html", "signin_page_text_confirmed_no_supplementary_content_read"),
    ]
    for name, url, status in metadata:
        records.append(file_record(root / name, url, status))
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "repository": REPO,
        "commit": COMMIT,
        "commit_date_from_official_patch": "2016-04-27T00:36:30-07:00",
        "source_identity": "author-published later TRPO-GAE implementation; correspondence to original GAE paper training code unconfirmed",
        "identity_evidence": {"author_writeup_url": GIST, "gist_file_revision": GIST_REVISION, "author_writeup_explicitly_names_repository_commit": True, "repository_readme_cites_gae_paper": True},
        "acquisition": "Official GitHub codeload fixed-commit archive and pinned author Gist raw file; not a git clone.",
        "execution_scope": "Only local download, extraction, source-text reads and manifest inventory. No upstream import, installation, execution or model training.",
        "paper_reading_scope": "No paper pages read by this code subtask; parent independently read paper and reported no repository link, only video supplement.",
        "external_access_limits": [
            {"url": f"https://api.github.com/repos/joschu/modular_rl/commits/{COMMIT}", "result": "HTTP 403 rate limit exceeded; no API snapshot saved; switched to official codeload and commit patch"},
            {"url": "https://joschu.net/", "result": "TLS handshake timeout; no author homepage snapshot or read claim"},
            {"url": "https://sites.google.com/site/gaepapersupp/", "result": "returned Google sign-in page; content not accessible in this retrieval"},
        ],
        "license_at_pinned_commit": "No LICENSE/COPYING file in fixed archive inventory. No license inferred from repository current state; upstream material remains under .references and is not a project delivery copy.",
        "archive_file_count": len(members),
        "extracted_source_file_count": len(SCOPES),
        "records": records,
        "archive_inventory": members,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"Manifest saved: {args.output}; archive files={len(members)}, extracted/read source files={len(SCOPES)}")
    print(f"Manifest SHA256: {digest(args.output.read_bytes())}")
    print(f"Archive SHA256: {digest(archive.read_bytes())}")


if __name__ == "__main__":
    main()
