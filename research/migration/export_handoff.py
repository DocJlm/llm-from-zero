"""Export this project's files and user-visible task records without editing Codex state."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import zipfile

THREAD_ID = "01a0b555-411a-7153-a72e-15519cec9434"
REPO_URL = "https://github.com/DocJlm/llm-from-zero.git"
ZIP_ROOT = "llm-handoff"
VISIBLE_TYPES = {
    "userMessage", "agentMessage", "collabAgentToolCall", "commandExecution",
    "fileChange", "imageGeneration", "imageView", "mcpToolCall", "plan", "webSearch",
}
SECRET_PATTERNS = [
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}\b"),
    re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}\b"),
]


def run(*args: str, cwd: Path | None = None) -> bytes:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True).stdout


def disk_path(path: Path) -> Path:
    """Keep logical paths readable while supporting deep Windows snapshot paths."""
    absolute = str(path.resolve())
    if os.name != "nt" or absolute.startswith("\\\\?\\"):
        return Path(absolute)
    if absolute.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + absolute[2:])
    return Path("\\\\?\\" + absolute)


def dump(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def identity(path: Path, base: Path) -> dict:
    digest = hashlib.sha256()
    length = 0
    with path.open("rb") as stream:
        while data := stream.read(1024 * 1024):
            digest.update(data)
            length += len(data)
    return {"path": path.relative_to(base).as_posix(), "bytes": length,
            "sha256": digest.hexdigest()}


def redact(value: object, counts: Counter) -> object:
    if isinstance(value, str):
        for pattern in SECRET_PATTERNS:
            value, count = pattern.subn("[REDACTED_CREDENTIAL_PATTERN]", value)
            counts["credential_pattern_replacements"] += count
        return value
    if isinstance(value, list):
        return [redact(item, counts) for item in value]
    if isinstance(value, dict):
        return {key: redact(item, counts) for key, item in value.items()}
    return value


def connection(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=ON")
    return conn


def export_task_records(codex_home: Path, destination: Path) -> dict:
    destination.mkdir()
    counts = Counter()
    state = connection(codex_home / "state_5.sqlite")
    threads = [dict(row) for row in state.execute(
        "WITH RECURSIVE family(id) AS (SELECT ? UNION SELECT child_thread_id "
        "FROM thread_spawn_edges JOIN family ON parent_thread_id=family.id) "
        "SELECT * FROM threads WHERE id IN family", (THREAD_ID,))]
    ids = {row["id"] for row in threads}
    edges = [dict(row) for row in state.execute("SELECT * FROM thread_spawn_edges")
             if row["parent_thread_id"] in ids and row["child_thread_id"] in ids]
    state.close()
    dump(destination / "threads.json", redact(threads, counts))
    dump(destination / "collaboration-edges.json", edges)
    goal_db = connection(codex_home / "goals_1.sqlite")
    goal = goal_db.execute("SELECT * FROM thread_goals WHERE thread_id=?", (THREAD_ID,)).fetchone()
    goal_db.close()
    dump(destination / "goal-snapshot.json", dict(goal) if goal else None)
    history = connection(codex_home / "thread_history_1.sqlite")
    history.execute("BEGIN")
    exports = []
    for thread in threads:
        tid = thread["id"]
        folder = destination / tid
        folder.mkdir()
        turns = [dict(row) for row in history.execute(
            "SELECT * FROM thread_turns WHERE thread_id=? ORDER BY rollout_ordinal", (tid,))]
        dump(folder / "turns.json", turns)
        kind_counts = Counter()
        omitted = Counter()
        with (folder / "visible-history.jsonl").open("x", encoding="utf-8", newline="\n") as raw, \
             (folder / "conversation.md").open("x", encoding="utf-8", newline="\n") as readable:
            readable.write(f"# {thread.get('agent_path') or '主任务'}\n\n任务 ID：{tid}\n\n")
            for row in history.execute(
                "SELECT * FROM thread_items WHERE thread_id=? ORDER BY rollout_ordinal", (tid,)):
                if row["item_type"] not in VISIBLE_TYPES:
                    omitted[row["item_type"]] += 1
                    continue
                record = dict(row)
                item = json.loads(record.pop("item_json"))
                # Text exported here is the app's user-visible projection, not reasoning items.
                if item.get("phase") == "analysis":
                    omitted["analysis_phase"] += 1
                    continue
                item = redact(item, counts)
                record["item"] = item
                raw.write(json.dumps(record, ensure_ascii=False) + "\n")
                kind_counts[row["item_type"]] += 1
                if row["item_type"] == "agentMessage":
                    readable.write("## 助手\n\n" + item.get("text", "") + "\n\n")
                elif row["item_type"] == "userMessage":
                    texts = [part.get("text", "") for part in item.get("content", [])
                             if isinstance(part, dict) and part.get("text")]
                    readable.write("## 用户\n\n" + "\n\n".join(texts) + "\n\n")
        exports.append({"thread_id": tid, "agent_path": thread.get("agent_path"),
                        "visible_items": dict(kind_counts), "omitted_internal_items": dict(omitted),
                        "turns": len(turns)})
        print(f"Exported task record {tid}: {sum(kind_counts.values())} visible items", flush=True)
    history.close()
    summary = {
        "format": "user-visible-history-export-v1", "root_thread_id": THREAD_ID,
        "exported_utc": datetime.now(timezone.utc).isoformat(), "threads": exports,
        "redactions": dict(counts),
        "scope": "Only this task and its descendant tasks; readable messages and structured visible tool records.",
        "not_a_native_import": True,
        "limits": ["Snapshot excludes later actions and the final packaging reply.",
                   "Internal reasoning/projection events, other chats and global databases are not copied.",
                   "Auth files, tokens, global config and browser sessions are not copied.",
                   "Pattern redaction is finite, not a claim of universal secret detection.",
                   "Use HANDOFF.md and START_HERE.md to continue; no supported native ZIP import was established."],
    }
    dump(destination / "export-summary.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", type=Path, required=True,
                        help="New desktop staging directory; .zip is created alongside it")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[2]
    destination = args.destination.resolve()
    zip_path = destination.with_suffix(".zip")
    verification_path = zip_path.with_suffix(".verification.json")
    checksum_path = zip_path.with_suffix(".sha256")
    if any(path.exists() for path in (destination, zip_path, verification_path, checksum_path)):
        raise SystemExit("A destination output already exists; choose a new name.")
    if source == destination or source in destination.parents:
        raise SystemExit("Put the handoff outside the project, not inside it.")
    if run("git", "status", "--porcelain", cwd=source).strip():
        raise SystemExit("Commit and push the frozen project before exporting.")
    head = run("git", "rev-parse", "HEAD", cwd=source).decode().strip()
    remote = run("git", "rev-parse", "origin/main", cwd=source).decode().strip()
    if head != remote:
        raise SystemExit("Local HEAD does not match origin/main.")
    destination.mkdir(parents=True)
    project = destination / "project"
    run("git", "clone", "--no-hardlinks", "--no-checkout", str(source), str(project))
    run("git", "remote", "set-url", "origin", REPO_URL, cwd=project)
    tracked = run("git", "ls-files", "-z", cwd=source).decode("utf-8").split("\0")
    for name in filter(None, tracked):
        original = source / name
        target = project / name
        disk_path(target.parent).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(disk_path(original), disk_path(target))
    run("git", "reset", "--mixed", "HEAD", cwd=project)
    if run("git", "status", "--porcelain", cwd=project).strip():
        raise SystemExit("Copied project does not match the frozen Git tree.")
    print(f"Copied clean project at {head}", flush=True)
    reference_count = 0
    skipped_links = []
    skipped_dependencies = []
    disk_source = disk_path(source)
    for parent, dirs, files in os.walk(disk_source / ".references", followlinks=False):
        for dirname in list(dirs):
            original = Path(parent) / dirname
            if dirname in {".venv", "venv", "node_modules", "__pycache__"}:
                skipped_dependencies.append(original.relative_to(disk_source).as_posix() + "/")
                dirs.remove(dirname)
            elif original.is_symlink():
                skipped_links.append(original.relative_to(disk_source).as_posix() + "/")
                dirs.remove(dirname)
        for filename in files:
            original = Path(parent) / filename
            if original.is_symlink():
                skipped_links.append(original.relative_to(disk_source).as_posix())
                continue
            target = disk_path(project / original.relative_to(disk_source))
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, target)
            reference_count += 1
        if reference_count and reference_count % 4000 == 0:
            print(f"Reference files copied: {reference_count}", flush=True)
    print(f"Saved {reference_count} upstream snapshot files", flush=True)
    codex_home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).resolve()
    task_summary = export_task_records(codex_home, destination / "task-records")
    for name in ("START_HERE.md", "HANDOFF.md", "CONTINUE_PROMPT.txt"):
        shutil.copyfile(project / name, destination / name)
    visual = codex_home / "visualizations" / "2026" / "09" / "18" / THREAD_ID
    if visual.is_dir():
        shutil.copytree(disk_path(visual), disk_path(destination / "task-assets" / "visualization"))
    print("Hashing package contents", flush=True)
    disk_destination = disk_path(destination)
    identities = [identity(path, disk_destination) for path in sorted(disk_destination.rglob("*")) if path.is_file()]
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(), "git_commit": head,
        "origin": REPO_URL, "root_thread_id": THREAD_ID,
        "publication": "Private backup; book first edition incomplete.",
        "files": identities, "total_uncompressed_bytes": sum(item["bytes"] for item in identities),
        "reference_files": reference_count, "skipped_reference_symlinks": skipped_links,
        "skipped_reference_dependency_dirs": skipped_dependencies, "zip_root": ZIP_ROOT,
        "task_threads": len(task_summary["threads"]),
        "excluded": ["node_modules", "Python virtual environments", "downloaded model weights",
                     "labs/runs", "site build/cache", "global Codex authentication/config/databases",
                     "other unrelated tasks", "internal reasoning events"],
    }
    dump(destination / "MANIFEST.json", manifest)
    print(f"Creating ZIP64: {len(identities)+1} files, {manifest['total_uncompressed_bytes']} source bytes", flush=True)
    with zipfile.ZipFile(zip_path, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=3,
                         allowZip64=True) as archive:
        for i, path in enumerate(sorted(disk_destination.rglob("*"))):
            if path.is_file():
                archive.write(path, ZIP_ROOT + "/" + path.relative_to(disk_destination).as_posix())
            if i and i % 5000 == 0:
                print(f"Archive progress: {i} entries", flush=True)
    print("Verifying every archived file against its SHA-256", flush=True)
    checked = 0
    with zipfile.ZipFile(zip_path) as archive:
        prefix = ZIP_ROOT + "/"
        saved = json.loads(archive.read(prefix + "MANIFEST.json"))
        if saved != manifest or len(archive.infolist()) != len(identities) + 1:
            raise SystemExit("Archive manifest/count mismatch")
        for item in identities:
            digest = hashlib.sha256()
            size = 0
            with archive.open(prefix + item["path"]) as stream:
                while data := stream.read(1024 * 1024):
                    digest.update(data)
                    size += len(data)
            if size != item["bytes"] or digest.hexdigest() != item["sha256"]:
                raise SystemExit(f"Archive content mismatch: {item['path']}")
            checked += 1
            if checked % 6000 == 0:
                print(f"Verified files: {checked}", flush=True)
    zip_id = identity(zip_path, zip_path.parent)
    verification = {"status": "passed", "zip": zip_id, "files_checked": checked,
                    "manifest_checked": True, "git_commit": head,
                    "checked_utc": datetime.now(timezone.utc).isoformat(),
                    "native_codex_import_tested": False}
    dump(verification_path, verification)
    with checksum_path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(zip_id["sha256"] + "  " + zip_path.name + "\n")
    print(json.dumps(verification, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
