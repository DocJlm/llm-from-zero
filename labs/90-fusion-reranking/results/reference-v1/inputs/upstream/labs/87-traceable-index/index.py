"""Offline, original teaching index. No model, embedding, network or source-code execution.

Supported source blocks and identity rules are intentionally bounded; see README.
expectations.json is never read by this execution entry point.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path, PureWindowsPath
import platform
import re
import sys

from jsonschema import Draft202012Validator
from markdown_it import MarkdownIt
from markdown_it.rules_block.table import escapedSplit  # pinned internal API, no copied algorithm

HERE = Path(__file__).resolve().parent
COLLECTION = "course-index-demo"
SUPPORTED = {"heading", "paragraph", "fence", "table"}
PARSER = {
    "implementation": "markdown-it-py", "version": "4.2.0", "mdurl_version": "0.1.2",
    "preset": "commonmark", "html": False, "enable": ["table"],
    "supported_top_level": ["heading", "paragraph", "fence", "table"],
    "structure_policy": "source-blocks-v1",
}
VALIDATOR = Draft202012Validator(json.loads((HERE / "location.schema.json").read_text(encoding="utf-8")))


class IndexRejected(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code + (": " + detail if detail else ""))
        self.code, self.detail = code, detail


def require(condition, code, detail=""):
    if not condition:
        raise IndexRejected(code, detail)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def identity(value):
    return sha(canonical(value))


def strict_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate_json_key", key)
        result[key] = value
    return result


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=strict_pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(IndexRejected("nonfinite_json", value)))


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(json_bytes(value))


def runtime_versions():
    actual = {name: version(name) for name in ["markdown-it-py", "mdurl", "jsonschema"]}
    require(actual == {"markdown-it-py": "4.2.0", "mdurl": "0.1.2", "jsonschema": "4.26.0"},
            "dependency_version_mismatch", str(actual))
    return {"python": platform.python_version(), "packages": actual}


def normalize(raw, max_raw_bytes):
    require(len(raw) <= max_raw_bytes, "source_too_large")
    require(not raw.startswith(b"\xef\xbb\xbf"), "bom_not_in_contract")
    try:
        original = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise IndexRejected("invalid_utf8", str(exc)) from exc
    require("\x00" not in original, "nul_not_in_contract")
    chars, boundaries, pos, bytepos = [], [0], 0, 0
    while pos < len(original):
        char = original[pos]
        if char == "\r":
            consumed = 2 if original[pos:pos + 2] == "\r\n" else 1
            pos += consumed
            bytepos += consumed
            chars.append("\n")
        else:
            pos += 1
            bytepos += len(char.encode("utf-8"))
            chars.append(char)
        boundaries.append(bytepos)
    text = "".join(chars)
    return {"text": text, "boundaries": boundaries, "raw_sha256": sha(raw),
            "normalized_sha256": sha(text.encode("utf-8"))}


def line_boundaries(text):
    # splitlines() would incorrectly treat U+2028 as another CommonMark source line.
    result = [0] + [i + 1 for i, char in enumerate(text) if char == "\n"]
    if result[-1] != len(text):
        result.append(len(text))
    return result


def validate_source_key(source):
    require(isinstance(source, dict) and set(source) == {"collection_id", "doc_id", "source_revision"},
            "invalid_source_identity")
    require(all(isinstance(v, str) and 1 <= len(v) <= 64 for v in source.values()), "invalid_source_identity")
    return tuple(source[k] for k in ("collection_id", "doc_id", "source_revision"))


def span(source, norm, start, end):
    return {
        "schema_version": "source-span-v1", "source": copy.deepcopy(source),
        "raw_sha256": norm["raw_sha256"], "normalized_sha256": norm["normalized_sha256"],
        "normalization": "utf8-lf-v1", "start_codepoint": start, "end_codepoint": end,
        "start_byte": norm["boundaries"][start], "end_byte": norm["boundaries"][end],
        "text": norm["text"][start:end],
    }


def validate_span(location, raw, source, norm):
    require(VALIDATOR.is_valid(location), "span_schema_rejected")
    require(location["source"] == source, "source_identity_mismatch")
    require(location["raw_sha256"] == norm["raw_sha256"]
            and location["normalized_sha256"] == norm["normalized_sha256"], "snapshot_hash_mismatch")
    start, end = int(location["start_codepoint"]), int(location["end_codepoint"])
    left, right = int(location["start_byte"]), int(location["end_byte"])
    require(0 <= start < end <= len(norm["text"]), "codepoint_range_rejected")
    require((left, right) == (norm["boundaries"][start], norm["boundaries"][end]), "byte_mapping_mismatch")
    require(norm["text"][start:end] == location["text"], "text_slice_mismatch")
    require(raw[left:right].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n") == location["text"],
            "raw_slice_mismatch")


def validate_pipeline(config):
    require(isinstance(config, dict) and set(config) == {"schema_version", "normalization", "parser", "chunker", "limits"},
            "invalid_pipeline")
    require(config["schema_version"] == "pipeline-v1" and config["normalization"] == "utf8-lf-v1"
            and config["parser"] == PARSER, "invalid_pipeline")
    chunker, limits = config["chunker"], config["limits"]
    require(isinstance(chunker, dict) and set(chunker) == {
        "implementation", "max_body_codepoints", "overlap_codepoints", "context_join"}, "invalid_pipeline")
    require(chunker["implementation"] == "source-chunks-v1"
            and chunker["context_join"] == "context-texts-then-body-separated-by-one-LF", "invalid_pipeline")
    maximum, overlap = chunker["max_body_codepoints"], chunker["overlap_codepoints"]
    require(type(maximum) is int and type(overlap) is int and 0 <= overlap < maximum, "invalid_pipeline")
    require(isinstance(limits, dict) and set(limits) == {
        "max_raw_bytes", "max_blocks_per_source", "max_chunks_per_source", "max_sources_per_stage"},
        "invalid_pipeline")
    require(all(type(v) is int and v > 0 for v in limits.values()), "invalid_pipeline")


def covered(text, ranges):
    mask = bytearray(len(text))
    for start, end in ranges:
        require(type(start) is int and type(end) is int and 0 <= start < end <= len(text), "invalid_block_range")
        mask[start:end] = b"\x01" * (end - start)
    require(all(mask[i] or char in " \t\n" for i, char in enumerate(text)), "uncovered_source")


def table_cells(line):
    cells = escapedSplit(line.strip())
    if cells and cells[0] == "":
        cells.pop(0)
    if cells and cells[-1] == "":
        cells.pop()
    return cells


def parse_blocks(norm, config):
    text = norm["text"]
    lines = line_boundaries(text)
    tokens = MarkdownIt("commonmark", {"html": False}).enable("table").parse(text)
    blocks, pos = [], 0
    while pos < len(tokens):
        token = tokens[pos]
        kind = token.type.removesuffix("_open")
        require(token.level == 0 and kind in SUPPORTED, "unsupported_structure", token.type)
        require(token.map is not None, "parser_map_missing")
        first, stop = token.map
        require(0 <= first < stop < len(lines), "parser_map_invalid")
        block = {"kind": kind, "start": lines[first], "end": lines[stop], "line_map": [first, stop]}
        if kind == "heading":
            block["level"] = int(token.tag[1:])
        elif kind == "fence":
            last_line = text[lines[stop - 1]:lines[stop]].removesuffix("\n")
            pattern = r" {0,3}" + re.escape(token.markup[0]) + "{" + str(len(token.markup)) + r",}[ \t]*"
            require(stop - first >= 2 and re.fullmatch(pattern, last_line), "unclosed_fence")
        elif kind == "table":
            require(stop - first >= 2, "table_shape_mismatch")
            columns = len(table_cells(text[lines[first]:lines[first + 1]]))
            rows = []
            for line in range(first + 2, stop):
                require(len(table_cells(text[lines[line]:lines[line + 1]])) == columns,
                        "table_shape_mismatch", f"source line {line + 1}")
                rows.append([lines[line], lines[line + 1]])
            block.update(header=[lines[first], lines[first + 2]], rows=rows, columns=columns)
        blocks.append(block)
        require(len(blocks) <= config["limits"]["max_blocks_per_source"], "too_many_blocks")
        if token.nesting == 1:
            end_type = kind + "_close"
            pos += 1
            while pos < len(tokens) and not (tokens[pos].level == 0 and tokens[pos].type == end_type):
                pos += 1
            require(pos < len(tokens), "parser_unbalanced")
        pos += 1
    covered(text, [(b["start"], b["end"]) for b in blocks])
    return blocks


def validate_blocks(blocks, norm, config):
    require(isinstance(blocks, list) and len(blocks) <= config["limits"]["max_blocks_per_source"], "invalid_blocks")
    lines = line_boundaries(norm["text"])
    last = 0
    for block in blocks:
        require(isinstance(block, dict) and block.get("kind") in SUPPORTED, "invalid_blocks")
        start, end = block.get("start"), block.get("end")
        require(type(start) is int and type(end) is int and last <= start < end <= len(norm["text"]), "invalid_blocks")
        row = block.get("line_map")
        require(isinstance(row, list) and len(row) == 2 and all(type(v) is int for v in row)
                and 0 <= row[0] < row[1] < len(lines), "invalid_blocks")
        require([lines[row[0]], lines[row[1]]] == [start, end], "invalid_blocks")
        if block["kind"] == "heading":
            require(type(block.get("level")) is int and 1 <= block["level"] <= 6, "invalid_blocks")
        if block["kind"] == "table":
            require(block.get("header") == [start, lines[row[0] + 2]], "invalid_blocks")
            require(block.get("rows") == [[lines[n], lines[n + 1]] for n in range(row[0] + 2, row[1])], "invalid_blocks")
        last = end
    covered(norm["text"], [(b["start"], b["end"]) for b in blocks])


def slice_blocks(blocks, norm, config):
    maximum = config["chunker"]["max_body_codepoints"]
    stride = maximum - config["chunker"]["overlap_codepoints"]
    chunks, headings, parents = [], [], []

    def emit(kind, start, end, context, warnings=()):
        flags = list(warnings)
        if end - start > maximum:
            flags.append("oversize")
        chunks.append({"kind": kind, "body": [start, end], "context": copy.deepcopy(context), "warnings": flags})
        require(len(chunks) <= config["limits"]["max_chunks_per_source"], "too_many_chunks")

    for block in blocks:
        kind, start, end = block["kind"], block["start"], block["end"]
        if kind == "heading":
            while parents and parents[-1]["level"] >= block["level"]:
                parents.pop()
            context = [{"role": "heading", "range": [p["start"], p["end"]]} for p in parents]
            headings.append({"body": [start, end], "context": context})
            parents.append(block)
            continue
        context = [{"role": "heading", "range": [p["start"], p["end"]]} for p in parents]
        if kind == "paragraph":
            left = start
            while left < end:
                right = min(left + maximum, end)
                emit(kind, left, right, context, ["window_split"] if end - start > maximum else [])
                if right == end:
                    break
                left += stride
        elif kind == "table" and block["rows"]:
            context.append({"role": "table_header", "range": block["header"]})
            group_start, group_end = block["rows"][0]
            for left, right in block["rows"][1:]:
                if right - group_start > maximum:
                    emit("table_rows", group_start, group_end, context)
                    group_start = left
                group_end = right
            emit("table_rows", group_start, group_end, context)
        else:
            emit("table_header_only" if kind == "table" else kind, start, end, context)
    represented = {tuple(c["range"]) for row in chunks for c in row["context"]}
    for heading in reversed(headings):
        if tuple(heading["body"]) not in represented:
            emit("heading_only", *heading["body"], heading["context"])
            represented.add(tuple(heading["body"]))
            represented.update(tuple(c["range"]) for c in heading["context"])
    chunks.sort(key=lambda item: (item["body"][0], item["body"][1], item["kind"]))
    validate_slices(chunks, norm, config)
    return chunks


def validate_slices(chunks, norm, config):
    require(isinstance(chunks, list) and len(chunks) <= config["limits"]["max_chunks_per_source"], "invalid_chunks")
    ranges = []
    for chunk in chunks:
        require(isinstance(chunk, dict) and set(chunk) == {"kind", "body", "context", "warnings"}, "invalid_chunks")
        require(chunk["kind"] in {"paragraph", "fence", "table_rows", "table_header_only", "heading_only"}, "invalid_chunks")
        require(isinstance(chunk["body"], list) and len(chunk["body"]) == 2 and isinstance(chunk["context"], list), "invalid_chunks")
        require(isinstance(chunk["warnings"], list) and all(w in {"window_split", "oversize"} for w in chunk["warnings"]), "invalid_chunks")
        ranges.append(chunk["body"])
        for item in chunk["context"]:
            require(isinstance(item, dict) and set(item) == {"role", "range"}
                    and item["role"] in {"heading", "table_header"}
                    and isinstance(item["range"], list) and len(item["range"]) == 2, "invalid_chunks")
            ranges.append(item["range"])
    covered(norm["text"], ranges)


def envelope(cache_type, descriptor, data):
    return {"cache_type": cache_type, "cache_key": identity(descriptor),
            "identity": copy.deepcopy(descriptor), "data": copy.deepcopy(data), "data_sha256": identity(data)}


def read_envelope(item, cache_type, descriptor):
    require(isinstance(item, dict) and set(item) == {"cache_type", "cache_key", "identity", "data", "data_sha256"},
            "cache_identity_mismatch")
    require(item["cache_type"] == cache_type and item["identity"] == descriptor
            and item["cache_key"] == identity(descriptor) and item["data_sha256"] == identity(item["data"]),
            "cache_identity_mismatch")
    return copy.deepcopy(item["data"])


def cache_get(cache, kind, descriptor, norm, config):
    key = identity(descriptor)
    if key not in cache:
        return None
    try:
        data = read_envelope(cache[key], kind, descriptor)
        (validate_blocks if kind == "parse" else validate_slices)(data, norm, config)
    except (IndexRejected, KeyError, TypeError, ValueError, IndexError) as exc:
        raise IndexRejected("cache_identity_mismatch", f"{kind}/{key}: {exc}") from exc
    return data


def read_entry(entry, source_root, maximum):
    validate_source_key(entry.get("source"))
    relative = entry.get("path")
    require(isinstance(relative, str) and relative, "invalid_source_path")
    require(not Path(relative).is_absolute() and not PureWindowsPath(relative).is_absolute()
            and not PureWindowsPath(relative).drive and "\\" not in relative, "source_path_outside")
    root = Path(source_root).resolve()
    path = (root / relative).resolve()
    require(path != root and path.is_relative_to(root), "source_path_outside")
    require(path.is_file(), "source_missing", relative)
    with path.open("rb") as stream:
        raw = stream.read(maximum + 1)
    require(len(raw) <= maximum, "source_too_large")
    require(sha(raw) == entry.get("raw_sha256") and len(raw) == entry.get("raw_bytes"), "source_hash_mismatch")
    return raw


def bind_chunks(shapes, source, raw, norm, config, access):
    pipeline_id = identity(config)
    result = []
    for shape in shapes:
        body = span(source, norm, *shape["body"])
        context = [{"role": c["role"], "span": span(source, norm, *c["range"])} for c in shape["context"]]
        for location in [body, *(c["span"] for c in context)]:
            validate_span(location, raw, source, norm)
        descriptor = {"source": copy.deepcopy(source), "raw_sha256": norm["raw_sha256"],
                      "pipeline_id": pipeline_id, "kind": shape["kind"], "body": shape["body"],
                      "context": shape["context"]}
        text = "\n".join([*(c["span"]["text"] for c in context), body["text"]])
        result.append({"chunk_id": identity(descriptor), "descriptor": descriptor, "pipeline_id": pipeline_id,
                       "kind": shape["kind"], "body": body, "context": context, "search_text": text,
                       "payload_sha256": sha(text.encode("utf-8")), "body_codepoints": len(body["text"]),
                       "search_codepoints": len(text), "search_utf8_bytes": len(text.encode("utf-8")),
                       "warnings": shape["warnings"], "access": copy.deepcopy(access), "access_id": identity(access)})
    return result


def validate_access(access):
    require(isinstance(access, dict) and set(access) == {"policy_id", "revision", "allow_groups"}, "invalid_access")
    require(all(isinstance(access[k], str) and access[k] for k in ("policy_id", "revision")), "invalid_access")
    groups = access["allow_groups"]
    require(isinstance(groups, list) and all(isinstance(g, str) and g for g in groups)
            and len(set(groups)) == len(groups), "invalid_access")


class Engine:
    """Single-process toy state. Stage work occurs on copies before the in-memory commit."""

    def __init__(self, manifest, profiles, source_root=None):
        self.source_root = Path(source_root or HERE / "sources").resolve()
        self.manifest, self.profiles = copy.deepcopy(manifest), copy.deepcopy(profiles)
        self.entries = {}
        for entry in manifest["sources"]:
            key = validate_source_key(entry["source"])
            require(key[0] == manifest["collection_id"], "collection_mismatch")
            if key in self.entries:
                require(self.entries[key]["raw_sha256"] == entry["raw_sha256"], "revision_conflict")
                raise IndexRejected("duplicate_source_revision")
            self.entries[key] = copy.deepcopy(entry)
        self.parse_cache, self.chunk_cache = {}, {}
        self.active, self.history, self.seen_docs, self.policy_bindings = None, [], set(), {}
        self.last_attempt = None

    def state_signature(self):
        return identity({"active": self.active, "history": self.history, "seen_docs": sorted(self.seen_docs),
                         "policy_bindings": sorted((list(k), v) for k, v in self.policy_bindings.items()),
                         "parse_cache": self.parse_cache, "chunk_cache": self.chunk_cache})

    def advance(self, stage, config):
        counts = dict(source_count=0, parse_calls=0, parse_hits=0, chunk_calls=0, chunk_hits=0)
        before = None if self.active is None else self.active["index_id"]
        try:
            candidate = self._build(stage, config, counts)
        except IndexRejected as exc:
            self.last_attempt = {"status": "rejected", "active_before": before, "active_after": before,
                                 "input_sha256": identity({"stage": stage, "pipeline": config}),
                                 "error": exc.code, "detail": exc.detail, "counts": counts}
            raise
        snapshot, updates, parse_cache, chunk_cache, seen, bindings, source_artifacts = candidate
        self.parse_cache, self.chunk_cache = parse_cache, chunk_cache
        self.seen_docs, self.policy_bindings = seen, bindings
        self.active = snapshot
        self.history.append(copy.deepcopy(snapshot))
        self.last_attempt = {"status": "accepted", "active_before": before, "active_after": snapshot["index_id"],
                             "counts": counts, "updates": updates}
        return {"snapshot": copy.deepcopy(snapshot), "attempt": copy.deepcopy(self.last_attempt),
                "source_artifacts": source_artifacts}

    def _build(self, stage, config, counts):
        validate_pipeline(config)
        require(isinstance(stage, dict) and set(stage) == {"label", "pipeline_profile", "sources"}, "invalid_stage")
        require(isinstance(stage["sources"], list) and len(stage["sources"]) <= config["limits"]["max_sources_per_stage"],
                "invalid_stage")
        parse_cache, chunk_cache = copy.deepcopy(self.parse_cache), copy.deepcopy(self.chunk_cache)
        seen, bindings = set(self.seen_docs), copy.deepcopy(self.policy_bindings)
        source_rows, chunks, artifacts, docs = [], [], [], set()
        for item in stage["sources"]:
            require(isinstance(item, dict) and set(item) == {"source", "access"}, "invalid_stage")
            source, access = item["source"], item["access"]
            key = validate_source_key(source)
            require(key[:2] not in docs, "duplicate_document")
            docs.add(key[:2])
            require(key in self.entries, "unknown_source", repr(key))
            validate_access(access)
            policy_key = (access["policy_id"], access["revision"])
            require(policy_key not in bindings or bindings[policy_key] == identity(access), "access_revision_conflict")
            bindings[policy_key] = identity(access)
            raw = read_entry(self.entries[key], self.source_root, config["limits"]["max_raw_bytes"])
            norm = normalize(raw, config["limits"]["max_raw_bytes"])
            counts["source_count"] += 1
            parse_identity = {"raw_sha256": norm["raw_sha256"], "normalization": config["normalization"],
                              "parser": config["parser"]}
            blocks = cache_get(parse_cache, "parse", parse_identity, norm, config)
            if blocks is None:
                counts["parse_calls"] += 1
                blocks = parse_blocks(norm, config)
                parse_cache[identity(parse_identity)] = envelope("parse", parse_identity, blocks)
            else:
                counts["parse_hits"] += 1
            chunk_identity = {"parse_key": identity(parse_identity), "chunker": config["chunker"]}
            shapes = cache_get(chunk_cache, "chunks", chunk_identity, norm, config)
            if shapes is None:
                counts["chunk_calls"] += 1
                shapes = slice_blocks(blocks, norm, config)
                chunk_cache[identity(chunk_identity)] = envelope("chunks", chunk_identity, shapes)
            else:
                counts["chunk_hits"] += 1
            chunks.extend(bind_chunks(shapes, source, raw, norm, config, access))
            source_rows.append({"source": copy.deepcopy(source), "raw_sha256": norm["raw_sha256"],
                                "normalized_sha256": norm["normalized_sha256"], "access": copy.deepcopy(access),
                                "access_id": identity(access)})
            artifacts.append({"source": copy.deepcopy(source), "normalized": norm, "blocks": blocks,
                              "parse_key": identity(parse_identity), "chunk_key": identity(chunk_identity)})
        source_rows.sort(key=lambda row: validate_source_key(row["source"]))
        chunks.sort(key=lambda row: (validate_source_key(row["body"]["source"]), row["body"]["start_codepoint"], row["chunk_id"]))
        require(len({r["chunk_id"] for r in chunks}) == len(chunks), "duplicate_chunk_identity")
        policy_id = identity([{"source": r["source"], "access_id": r["access_id"]} for r in source_rows])
        descriptor = {"schema_version": "traceable-index-v1", "pipeline": copy.deepcopy(config),
                      "pipeline_id": identity(config), "policy_id": policy_id, "sources": source_rows, "chunks": chunks}
        snapshot = {"index_id": identity(descriptor), **descriptor}
        old = {} if self.active is None else {tuple(validate_source_key(r["source"])[:2]): r for r in self.active["sources"]}
        new = {tuple(validate_source_key(r["source"])[:2]): r for r in source_rows}
        added = set(new) - set(old)
        updates = {
            "added": sorted(k[1] for k in added - seen), "reintroduced": sorted(k[1] for k in added & seen),
            "removed": sorted(k[1] for k in set(old) - set(new)),
            "revision_changed": sorted(k[1] for k in set(new) & set(old) if new[k]["source"] != old[k]["source"]),
            "access_changed": sorted(k[1] for k in set(new) & set(old) if new[k]["access_id"] != old[k]["access_id"]),
            "pipeline_changed": self.active is not None and self.active["pipeline_id"] != snapshot["pipeline_id"],
        }
        seen.update(new)
        return snapshot, updates, parse_cache, chunk_cache, seen, bindings, artifacts

    def candidates(self, request):
        require(isinstance(request, dict) and set(request) == {"actor_id", "query", "index_id", "policy_id"}, "invalid_query")
        require(all(isinstance(v, str) for v in request.values()), "invalid_query")
        require(self.active is not None, "no_active_index")
        require(request["index_id"] == self.active["index_id"] and request["policy_id"] == self.active["policy_id"], "stale_index")
        actor = self.profiles["actors"].get(request["actor_id"])
        require(actor is not None, "unknown_actor")
        groups = set(actor["groups"])
        # No scoring or query-text permission inference occurs here.
        return copy.deepcopy([row for row in self.active["chunks"] if groups.intersection(row["access"]["allow_groups"])])


def request_for(engine, actor, query=""):
    return {"actor_id": actor, "query": query, "index_id": engine.active["index_id"], "policy_id": engine.active["policy_id"]}


def load_inputs():
    return (load_json(HERE / "source-manifest.json"), load_json(HERE / "profiles.json"),
            load_json(HERE / "stages.json")["stages"], load_json(HERE / "pipeline.json")["profiles"])


def run_boundaries(config):
    results = []
    for case in load_json(HERE / "boundary-inputs.json"):
        raw = (HERE / case["file"]).read_bytes()
        require(sha(raw) == case["raw_sha256"] and raw.decode("utf-8") == case["text"], "boundary_identity_mismatch")
        norm = normalize(raw, config["limits"]["max_raw_bytes"])
        blocks = parse_blocks(norm, config)
        shapes = slice_blocks(blocks, norm, config)
        source = dict(collection_id="boundary-demo", doc_id=case["id"], source_revision="v1")
        chunks = bind_chunks(shapes, source, raw, norm, config, {"policy_id": "demo", "revision": "v1", "allow_groups": []})
        results.append({"id": case["id"], "status": "accepted", "normalized": norm, "blocks": blocks, "chunks": chunks})
    return results


def invalid_action(case, base, stages, configs, snapshots):
    kind, data = case["kind"], case["input"]
    config = configs["P1"]
    if kind == "raw":
        raw = bytes.fromhex(data["value"]) if data["encoding"] == "hex" else data["value"].encode("utf-8")
        norm = normalize(raw, config["limits"]["max_raw_bytes"])
        slice_blocks(parse_blocks(norm, config), norm, config)
    elif kind == "manifest_entry":
        read_entry(data, base.source_root, config["limits"]["max_raw_bytes"])
    elif kind == "revision_pair":
        Engine({"collection_id": COLLECTION, "sources": data["entries"]}, base.profiles)
    elif kind == "pipeline":
        base.advance(stages[2], data)
    elif kind == "span":
        src = dict(collection_id=COLLECTION, doc_id="C01", source_revision="card-v1")
        raw = read_entry(base.entries[validate_source_key(src)], base.source_root, config["limits"]["max_raw_bytes"])
        validate_span(data, raw, src, normalize(raw, config["limits"]["max_raw_bytes"]))
    elif kind == "cache_envelope":
        cache = base.parse_cache if data["cache_type"] == "parse" else base.chunk_cache
        key = next(iter(cache))
        read_envelope(data, data["cache_type"], cache[key]["identity"])
    elif kind == "query":
        snapshot = snapshots[data["index_stage"]]
        request = {"actor_id": data["actor_id"], "query": data["query"], "index_id": snapshot["index_id"],
                   "policy_id": snapshot["policy_id"]}
        request.update({k: v for k, v in data.items() if k not in {"actor_id", "query", "index_stage"}})
        base.candidates(request)
    elif kind == "stage":
        base.advance(data, configs[data["pipeline_profile"]])
    else:
        raise IndexRejected("unknown_fixture_kind", kind)


def run_invalid(manifest, profiles, stages, configs):
    base = Engine(manifest, profiles)
    snapshots = {}
    for stage in stages[:2]:
        snapshots[stage["label"]] = base.advance(stage, configs[stage["pipeline_profile"]])["snapshot"]
    records = []
    for line in (HERE / "invalid-inputs.jsonl").read_text(encoding="utf-8").splitlines():
        case = json.loads(line, object_pairs_hook=strict_pairs)
        before = base.state_signature()
        try:
            invalid_action(case, base, stages, configs, snapshots)
            actual, detail = "unexpected_accept", ""
        except IndexRejected as exc:
            actual, detail = exc.code, exc.detail
        records.append({"id": case["id"], "actual_error": actual, "detail": detail,
                        "state_unchanged": before == base.state_signature(),
                        "input_sha256": identity(case["input"])})
    return records


def run_cache_faults(manifest, profiles, stages, configs):
    records = []
    for kind in ["parse", "chunks"]:
        for mutation in ["bad_digest", "invalid_range_with_resealed_digest"]:
            base = Engine(manifest, profiles)
            base.advance(stages[0], configs["P1"])
            cache = base.parse_cache if kind == "parse" else base.chunk_cache
            key = next(iter(cache))
            if mutation == "bad_digest":
                cache[key]["data_sha256"] = "0" * 64
            else:
                row = cache[key]["data"][0]
                if kind == "parse":
                    row["start"], row["end"] = 99, 2
                else:
                    row["body"] = [99, 2]
                cache[key]["data_sha256"] = identity(cache[key]["data"])
            injected = copy.deepcopy(cache[key])
            before = base.state_signature()
            try:
                base.advance(stages[1], configs["P1"])
                error = "unexpected_accept"
            except IndexRejected as exc:
                error = exc.code
            records.append({"cache_type": kind, "mutation": mutation, "cache_key": key,
                            "injected_envelope": injected, "actual_error": error,
                            "state_unchanged": base.state_signature() == before,
                            "attempt": copy.deepcopy(base.last_attempt)})
    return records


def run(out):
    versions = runtime_versions()
    out = Path(out).resolve()
    require(not out.exists(), "output_exists", str(out))
    out.mkdir(parents=True, exist_ok=False)
    manifest, profiles, stages, configs = load_inputs()
    # Preserve all authored inputs and executable source bytes, including raw CRLF files.
    for name in ["source-manifest.json", "profiles.json", "stages.json", "pipeline.json", "location.schema.json",
                 "boundary-inputs.json", "invalid-inputs.jsonl", "index.py", "test_index.py", "requirements.txt", "README.md", "FIXTURES.md"]:
        raw = (HERE / name).read_bytes()
        target = out / "inputs" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    for folder in ["sources", "boundary-inputs"]:
        for source_file in sorted((HERE / folder).iterdir()):
            target = out / "inputs" / folder / source_file.name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source_file.read_bytes())
    engine = Engine(manifest, profiles)
    stage_reports = []
    for stage in stages:
        label, config = stage["label"], configs[stage["pipeline_profile"]]
        result = engine.advance(stage, config)
        cold = Engine(manifest, profiles).advance(stage, config)
        same = result["snapshot"] == cold["snapshot"]
        require(same, "incremental_full_mismatch", label)
        pools = {}
        for actor in profiles["actors"]:
            query = request_for(engine, actor, "任意查询不改变访问组")
            candidates = engine.candidates(query)
            pools[actor] = {"request": query, "chunk_ids": [row["chunk_id"] for row in candidates],
                            "doc_ids": sorted({row["body"]["source"]["doc_id"] for row in candidates})}
        write_json(out / "stages" / label / "index.json", result["snapshot"])
        write_json(out / "stages" / label / "update.json", result["attempt"])
        write_json(out / "stages" / label / "source-artifacts.json", result["source_artifacts"])
        write_json(out / "stages" / label / "candidate-pools.json", pools)
        write_json(out / "stages" / label / "full-rebuild.json", {
            "same_current_records": same, "cold_counts": cold["attempt"]["counts"], "snapshot": cold["snapshot"]})
        # Publish persisted pointer only after this stage's artifacts were completely written.
        pointer = {"stage": label, "index_id": engine.active["index_id"], "policy_id": engine.active["policy_id"]}
        temp = out / "active.pending.json"
        temp.write_bytes(json_bytes(pointer))
        os.replace(temp, out / "active.json")
        stage_reports.append({"stage": label, "index_id": engine.active["index_id"],
                              "chunks": len(engine.active["chunks"]), **result["attempt"]["counts"],
                              "full_rebuild_equal": same})
    write_json(out / "caches" / "parse.json", engine.parse_cache)
    write_json(out / "caches" / "chunks.json", engine.chunk_cache)
    write_json(out / "boundary-results.json", run_boundaries(configs["P1"]))
    invalid = run_invalid(manifest, profiles, stages, configs)
    faults = run_cache_faults(manifest, profiles, stages, configs)
    write_json(out / "invalid-results.json", invalid)
    write_json(out / "cache-fault-results.json", faults)
    require(all(r["actual_error"] != "unexpected_accept" and r["state_unchanged"] for r in invalid + faults),
            "diagnostic_failure")
    artifacts = [{"path": p.relative_to(out).as_posix(), "bytes": len(p.read_bytes()), "sha256": sha(p.read_bytes())}
                 for p in sorted(out.rglob("*")) if p.is_file()]
    report = {"status": "offline_index_run_complete", "scope": "authored documents, source coordinates, bounded Markdown blocks, cache/update/ACL toy lifecycle",
              "model_calls": 0, "embeddings_computed": 0, "independent_review": "not_performed",
              "versions": versions, "stages": stage_reports, "invalid_inputs": len(invalid),
              "actual_cache_faults": len(faults), "artifacts": artifacts}
    write_json(out / "report.json", report)
    return report


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error(f"{option_string} may appear only once")
        setattr(namespace, self.dest, values)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", required=True, action=Once)
    args = parser.parse_args(argv)
    try:
        report = run(args.out)
    except (IndexRejected, OSError, ValueError) as exc:
        print(json.dumps({"status": "failed", "error": getattr(exc, "code", type(exc).__name__), "detail": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps({k: report[k] for k in ["status", "stages", "invalid_inputs", "actual_cache_faults"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
