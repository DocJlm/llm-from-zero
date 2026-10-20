"""Acquire pinned TinyStories files and convert the frozen prefix without model scoring."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import re
import sys
import urllib.request
from prepare_v1 import load, dump, normalize, inside, need

CHUNK_BYTES = 1024 * 1024
MAX_STORY_BYTES = 8 * 1024 * 1024


def digest_file(path):
    digest, size = hashlib.sha256(), 0
    with Path(path).open("rb") as f:
        while block := f.read(CHUNK_BYTES):
            digest.update(block)
            size += len(block)
    return size, digest.hexdigest()


def write_new(path, value):
    with Path(path).open("xb") as f:
        f.write(dump(value))


def read_lock(path):
    raw = Path(path).read_bytes()
    lock = load(raw)
    need(lock["schema"] == "small-lm-source-lock-v1", "source lock schema")
    need({x["filename"] for x in lock["files"]} == {"TinyStories-train.txt", "TinyStories-valid.txt"}, "locked source names")
    need(len(lock["files"]) == 2, "duplicate source entries")
    for entry in lock["files"]:
        need(type(entry["bytes"]) is int and entry["bytes"] > 0, "positive source size")
        need(re.fullmatch("[0-9a-f]{64}", entry["sha256_from_lfs_metadata"]) is not None, "source digest format")
        need(type(entry["url"]) is str and entry["url"].startswith(("https://", "http://127.0.0.1:")), "source URL")
    subset = lock["planned_subset"]
    for name in ["train_file_complete_stories", "validation_file_complete_stories"]:
        need(type(subset[name]) is int and subset[name] > 0, "positive subset size")
    a, b = subset["train_hash_buckets"], subset["development_hash_buckets"]
    need(all(type(x) is int for x in a+b), "integer hash buckets")
    need(len(a+b) == len(set(a+b)) == 10 and set(a+b) == set(range(10)) and a and b, "disjoint exhaustive hash buckets")
    need(type(subset["train_dev_salt"]) is str and subset["train_dev_salt"].isascii() and subset["train_dev_salt"], "ASCII salt")
    return lock, hashlib.sha256(raw).hexdigest()


def download_file(entry, target, progress=None):
    """Write a new partial file; publish its final name only after full size/SHA verification."""
    target = Path(target)
    partial = target.with_name(target.name + ".partial")
    need(not target.exists() and not partial.exists(), "source target or partial already exists")
    expected = entry["bytes"]
    request = urllib.request.Request(entry["url"], headers={
        "User-Agent": "llm-from-zero-data-audit",
        "Accept-Encoding": "identity",
        "Range": f"bytes=0-{expected-1}",
    })
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with urllib.request.urlopen(request, timeout=40) as response:
        need(response.status in (200, 206), "source HTTP status")
        encoding = response.headers.get("Content-Encoding", "identity")
        need(encoding.lower() == "identity", "unexpected source content encoding")
        if response.status == 206:
            need(response.headers.get("Content-Range") == f"bytes 0-{expected-1}/{expected}", "partial response is not the full locked file")
        length = response.headers.get("Content-Length")
        if length is not None:
            need(int(length) == expected, "source Content-Length mismatch")
        status = response.status
        content_range = response.headers.get("Content-Range")
        size, digest, last_progress = 0, hashlib.sha256(), 0
        with partial.open("xb") as f:
            while block := response.read(min(CHUNK_BYTES, expected-size+1)):
                f.write(block)
                digest.update(block)
                size += len(block)
                need(size <= expected, "source exceeds locked size")
                if progress is not None and (size-last_progress >= 64*CHUNK_BYTES or size == expected):
                    progress({"file": target.name, "received_bytes": size, "expected_bytes": expected})
                    last_progress = size
    need(size == expected, "source size mismatch")
    need(digest.hexdigest() == entry["sha256_from_lfs_metadata"], "source SHA mismatch")
    # Both literal paths share this new destination directory; no recursive filesystem move.
    partial.rename(target)
    return {"filename": target.name, "bytes": size, "sha256": digest.hexdigest(),
            "url": entry["url"], "http_status": status, "content_range": content_range,
            "started_utc": started, "finished_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "full_file_verified": True}


def acquire(lock_path, output, progress=None):
    lock, lock_sha = read_lock(lock_path)
    output = Path(output)
    need(not output.exists(), "acquisition output already exists")
    output.mkdir(parents=True, exist_ok=False)
    write_new(output/"source-lock-used.json", lock)
    completed = []
    try:
        for entry in lock["files"]:
            result = download_file(entry, inside(output, entry["filename"]), progress)
            completed.append(result)
            write_new(output/(entry["filename"]+".receipt.json"), result)
    except Exception as error:
        write_new(output/"failure.json", {"error_type": type(error).__name__, "message": str(error),
                                         "completed_files": completed, "partial_files_preserved": True})
        raise
    receipt = {"schema": "small-lm-public-acquisition-v1", "lock_sha256": lock_sha,
               "repository": lock["repository"], "revision": lock["revision"], "files": completed,
               "payload_redistributed_by_this_book": False, "content_reading_credit": False}
    write_new(output/"acquisition.json", receipt)
    return receipt


def source_identity(lock, source_dir):
    result = []
    for entry in lock["files"]:
        path = inside(source_dir, entry["filename"])
        size, digest = digest_file(path)
        need(size == entry["bytes"] and digest == entry["sha256_from_lfs_metadata"], "full source identity mismatch")
        result.append({"filename": entry["filename"], "bytes": size, "sha256": digest})
    return result


def complete_prefix(path, count):
    """Read first N complete blocks; preserve each block's raw byte offsets and content."""
    selected, buffer, begin, position = [], bytearray(), 0, 0
    with Path(path).open("rb") as f:
        # Limited readline avoids allocating an unbounded malformed line.
        while line := f.readline(MAX_STORY_BYTES+1):
            line_start = position
            position += len(line)
            need(len(line) <= MAX_STORY_BYTES, "story line exceeds format bound")
            marker = line.removesuffix(b"\n").removesuffix(b"\r")
            if marker == b"<|endoftext|>":
                raw = bytes(buffer)
                text = normalize(raw.decode("utf-8", errors="strict"))
                need(bool(text.strip()), "empty source story")
                selected.append({"ordinal": len(selected)+1, "start_byte": begin,
                                 "stop_byte": line_start, "delimiter_stop_byte": position, "raw": raw, "text": text})
                if len(selected) == count:
                    return selected
                buffer.clear()
                begin = position
            else:
                buffer.extend(line)
                need(len(buffer) <= MAX_STORY_BYTES, "story exceeds format bound")
    raise ValueError("not enough complete source stories")


def bucket(normalized_sha, salt):
    encoded = (salt+":"+normalized_sha).encode("ascii")
    return int(hashlib.sha256(encoded).hexdigest(), 16) % 10


def convert(lock_path, source_dir, output):
    lock, lock_sha = read_lock(lock_path)
    output = Path(output)
    need(not output.exists(), "conversion output already exists")
    identities = source_identity(lock, Path(source_dir).resolve())
    subset = lock["planned_subset"]
    stories = {}
    by_name = {x["filename"]: x for x in lock["files"]}
    for kind, count in [("train", subset["train_file_complete_stories"]),
                        ("valid", subset["validation_file_complete_stories"])]:
        filename = f"TinyStories-{kind}.txt"
        stories[kind] = complete_prefix(inside(source_dir, filename), count)
    # Validate everything above before creating a new output directory.
    output.mkdir(parents=True, exist_ok=False)
    (output/"raw").mkdir()
    records, groups, split_counts = [], {}, {"train": 0, "validation": 0, "test": 0}
    for kind, selected in stories.items():
        filename = f"TinyStories-{kind}.txt"
        for story in selected:
            normalized_sha = hashlib.sha256(story["text"].encode("utf-8")).hexdigest()
            hashed_bucket = bucket(normalized_sha, subset["train_dev_salt"])
            split = ("train" if hashed_bucket in subset["train_hash_buckets"] else "validation") if kind == "train" else "test"
            identifier = f"tinystories-{kind}-{story['ordinal']:08d}"
            relative = "raw/"+identifier+".txt"
            with (output/relative).open("xb") as f:
                f.write(story["raw"])
            # This is an observable exact-text group within one upstream file, not a known generation family.
            group = "observed-exact-"+kind+"-"+normalized_sha
            record = {"id": identifier, "source_group": group, "split": split, "path": relative,
                      "raw_sha256": hashlib.sha256(story["raw"]).hexdigest(),
                      "source_ref": by_name[filename]["url"], "source_story_ordinal": story["ordinal"],
                      "source_start_byte": story["start_byte"], "source_stop_byte": story["stop_byte"],
                      "source_delimiter_stop_byte": story["delimiter_stop_byte"],
                      "license": lock["card_declared_license"],
                      "provenance": "upstream_synthetic_story_generation_group_unknown",
                      "normalized_sha256_at_import": normalized_sha,
                      "train_development_bucket": hashed_bucket if kind == "train" else None}
            records.append(record)
            groups.setdefault(normalized_sha, []).append({"id": identifier, "split": split})
            split_counts[split] += 1
    with (output/"records.jsonl").open("xb") as f:
        for record in records:
            f.write((json.dumps(record, ensure_ascii=False, allow_nan=False)+"\n").encode("utf-8"))
    report = {"schema": "small-lm-public-conversion-v1", "lock_sha256": lock_sha,
              "source_files": identities, "selected_stories": {k: len(v) for k, v in stories.items()},
              "split_counts_before_quarantine": split_counts,
              "exact_groups": [v for v in groups.values() if len(v) > 1],
              "raw_index_sha256": hashlib.sha256((output/"records.jsonl").read_bytes()).hexdigest(),
              "source_group_meaning": "observed exact text within each upstream file, not independent generation lineage",
              "bucket_rule": "int(SHA256(ASCII(salt + ':' + normalized_text_sha256)).hexdigest(),16) % 10",
              "pending": ["downstream cross-split exact quarantine and preparation", "scientific scores"],
              "normalization": "same NFC and newline rule as prepare_v1.py",
              "near_duplicates_or_prompt_lineage_resolved": False, "semantic_full_reading": False,
              "model_scored": False, "payload_redistributed_by_this_book": False}
    write_new(output/"conversion.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["acquire", "convert"])
    parser.add_argument("--lock", required=True, type=Path)
    parser.add_argument("--source-dir", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.action == "acquire":
        result = acquire(args.lock, args.output, lambda x: print(json.dumps(x), flush=True))
        print(json.dumps({"full_files_verified": len(result["files"]), "content_reading_credit": False}))
    else:
        need(args.source_dir is not None, "convert requires --source-dir")
        result = convert(args.lock, args.source_dir, args.output)
        print(json.dumps({k: result[k] for k in ["selected_stories", "split_counts_before_quarantine", "model_scored"]}))


if __name__ == "__main__":
    main()
