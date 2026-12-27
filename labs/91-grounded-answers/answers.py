"""Bounded offline evidence packets and mechanical quotation checks.

No model weights, forward pass, network, semantic grader or reference answers.
The caller supplies response bytes and a trusted request/packet envelope.
"""
from __future__ import annotations

import copy
from decimal import Decimal, InvalidOperation
import hashlib
import importlib.util
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import re

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

from jsonschema import Draft202012Validator
from transformers import AutoTokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FREEZE = "research/application-rag-fixtures-freeze-v1.json"
INPUT_NAMES = ("config.json", "template.json", "sources.json", "authored-corpus.json",
               "response-schema.json", "source-raw-inputs.json")


class Rejected(Exception):
    def __init__(self, code, detail=""):
        self.code, self.detail = code, detail
        super().__init__(code + (": " + detail if detail else ""))


def require(ok, code, detail=""):
    if not ok:
        raise Rejected(code, detail)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def identity(value):
    return sha(canonical(value))


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def binding(path, root=ROOT):
    path = Path(path)
    raw = path.read_bytes()
    return {"path": path.relative_to(root).as_posix(), "bytes": len(raw), "sha256": sha(raw)}


def checked_bytes(raw, expected, code):
    require(len(raw) == expected["bytes"] and sha(raw) == expected["sha256"], code,
            expected["path"])
    return raw


def safe_path(root, relative):
    path = (root / relative).resolve()
    require(path.is_relative_to(root.resolve()), "path_outside_root", relative)
    return path


def read_bound(root, expected, code):
    path = safe_path(root, expected["path"])
    require(path.is_file(), code, expected["path"] + " missing")
    return checked_bytes(path.read_bytes(), expected, code)


def frozen_binding(name, root=ROOT):
    manifest = json.loads((root / FREEZE).read_bytes())
    expected = [b for b in manifest["files"] if b["path"] == "labs/91-grounded-answers/" + name]
    require(len(expected) == 1, "configuration_hash_mismatch", name)
    return expected[0]


def read_frozen(name, root=ROOT):
    return read_bound(root, frozen_binding(name, root), "configuration_hash_mismatch")


def text_range(text, start, end):
    return {"codepoints": [start, end],
            "utf8_text_bytes": [len(text[:start].encode("utf-8")),
                                len(text[:end].encode("utf-8"))]}


class ObjectPairs(list):
    """Retain duplicate keys until the duplicate/depth policy has run."""


def strict_response_json(raw_text, depth_limit):
    def bad_constant(value):
        raise Rejected("json_syntax_rejected", value)

    try:
        value = json.loads(raw_text, object_pairs_hook=ObjectPairs,
                           parse_constant=bad_constant, parse_float=Decimal)
    except InvalidOperation as exc:
        raise Rejected("finite_numbers_rejected") from exc
    except (ValueError, RecursionError) as exc:
        raise Rejected("json_syntax_rejected", str(exc)) from exc
    stack = [(value, 0)]
    while stack:
        item, parent_depth = stack.pop()
        container = isinstance(item, list)
        depth = parent_depth + int(container)
        require(depth <= depth_limit, "json_depth_rejected", str(depth))
        if isinstance(item, ObjectPairs):
            keys = [k for k, _ in item]
            require(len(keys) == len(set(keys)), "duplicate_keys_rejected")
            stack.extend((k, depth) for k in keys)
            stack.extend((v, depth) for _, v in item)
        elif isinstance(item, list):
            stack.extend((v, depth) for v in item)
        elif isinstance(item, Decimal):
            require(math.isfinite(item), "finite_numbers_rejected")
        elif isinstance(item, str):
            require(not any(0xD800 <= ord(c) <= 0xDFFF for c in item), "unicode_rejected")

    def convert(item):
        if isinstance(item, ObjectPairs):
            return {k: convert(v) for k, v in item}
        if isinstance(item, list):
            return [convert(v) for v in item]
        # The only numeric field is occurrence (1..64). Convert only exact
        # integers. Keep fractions as Decimal so the integer schema rejects
        # them, including 1.99999999999999999. The finite check above bounds
        # positive exponents before any integer allocation.
        if isinstance(item, Decimal) and item == item.to_integral_value():
            return int(item)
        return item
    return convert(value)


class Engine:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()
        self.inputs = {n: json.loads(read_frozen(n, self.root)) for n in INPUT_NAMES}
        self.config = self.inputs["config.json"]
        self.template = self.inputs["template.json"]
        self.sources = self.inputs["sources.json"]
        self.corpus = self.inputs["authored-corpus.json"]
        self.raw_config = self.inputs["source-raw-inputs.json"]
        self.runtime = {"python": platform.python_version(),
                        "packages": {n: version(n) for n in self.config["runtime"]}}
        require(self.runtime["packages"] == self.config["runtime"], "runtime_mismatch")
        for spec in self.config["model_files"]:
            read_bound(self.root, spec, "model_file_hash_mismatch")
        for spec in self.raw_config["bindings"]:
            read_bound(self.root, spec, "source_hash_mismatch")
        self.report = json.loads(read_bound(self.root, self.sources["report"], "source_hash_mismatch"))
        index_path = self.root / "labs/87-traceable-index/index.py"
        spec = importlib.util.spec_from_file_location("lab91_fixed_lab87", index_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.normalize = module.normalize
        self.manifest = json.loads((index_path.parent / "source-manifest.json").read_bytes())
        self.raw_bindings = {b["path"]: b for b in self.raw_config["bindings"]}
        self.raw_sources = {}
        self.tokenizer = AutoTokenizer.from_pretrained(
            safe_path(self.root, self.config["model"]["directory"]),
            use_fast=True, local_files_only=True, trust_remote_code=False)
        require(self.tokenizer.is_fast, "tokenizer_contract_mismatch")
        schema = self.inputs["response-schema.json"]
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema)
        self.contract = {
            "inputs": [frozen_binding(n, self.root) for n in INPUT_NAMES],
            "freeze": binding(self.root / FREEZE, self.root),
            "model": self.config["model"], "model_files": self.config["model_files"],
            "runtime": self.runtime,
            "chat_template_sha256": sha(self.tokenizer.chat_template.encode("utf-8")),
            "implementation": binding(Path(__file__), ROOT),
            "source_scope": self.config["source_scope"],
        }
        self.contract_id = identity(self.contract)
        self.issued = set()
        self.encoding_calls = 0

    def state(self):
        return {"issued_packets": sorted(self.issued), "encoding_calls": self.encoding_calls,
                "contract_id": self.contract_id}

    def _validate_request(self, request):
        fields = {"request_id", "source_key", "query", "actor_id",
                  "input_token_limit", "allow_historical"}
        require(isinstance(request, dict) and set(request) == fields, "request_schema")
        require(all(isinstance(request[k], str) for k in
                    ("request_id", "source_key", "query", "actor_id")), "request_schema")
        require(re.fullmatch(r"R[0-9]{2}", request["request_id"]) is not None
                and request["allow_historical"] is False, "request_schema")
        limit = request["input_token_limit"]
        require(type(limit) is int and 0 < limit <= self.config["budget"]["input_token_limit"],
                "invalid_budget")
        require(request["source_key"] in self.sources["sources"], "unknown_source")
        source = self.sources["sources"][request["source_key"]]
        original = source.get("expected_request", source)
        require(all(request[k] == original[k] for k in ("query", "actor_id")),
                "source_request_mismatch")
        return source

    def _raw_source(self, source):
        key = identity(source)
        if key not in self.raw_sources:
            matches = [s for s in self.manifest["sources"] if s["source"] == source]
            require(len(matches) == 1, "source_identity_mismatch")
            entry = matches[0]
            path = self.raw_config["source_root"] + "/" + entry["path"]
            require(path in self.raw_bindings, "unbound_raw_source", path)
            spec = self.raw_bindings[path]
            raw = read_bound(self.root, spec, "source_hash_mismatch")
            require(sha(raw) == entry["raw_sha256"] and len(raw) == entry["raw_bytes"],
                    "source_identity_mismatch")
            self.raw_sources[key] = (self.normalize(raw, len(raw)), spec)
        return self.raw_sources[key]

    def _parts(self, text, original_parts, file_binding, pointer):
        result, start = [], 0
        for part in original_parts:
            part = copy.deepcopy(part)
            end = start + len(part["text"])
            require(text[start:end] == part["text"], "source_parts_mismatch")
            if part["kind"] == "synthetic_separator":
                origin = {"kind": "synthetic_separator", "raw_coordinates": None}
            elif "raw_bytes" in part:
                norm, spec = self._raw_source(part["source"])
                a, b = part["codepoints"]
                require(part["raw_sha256"] == norm["raw_sha256"]
                        and norm["text"][a:b] == part["text"]
                        and part["raw_bytes"] == [norm["boundaries"][a], norm["boundaries"][b]],
                        "source_parts_mismatch")
                origin = {"kind": "raw_file", "file": spec, "source": part["source"],
                          "normalized_codepoints": [a, b], "raw_bytes": part["raw_bytes"],
                          "normalization": "utf8-lf-v1"}
            else:
                require(part["codepoints"] == [0, len(text)]
                        and part["utf8_text_bytes"] == [0, len(text.encode("utf-8"))]
                        and part["text"] == text, "source_parts_mismatch")
                origin = {"kind": "json_string_value", "file": file_binding,
                          "json_pointer": pointer, "codepoints": part["codepoints"],
                          "utf8_text_bytes": part["utf8_text_bytes"],
                          "byte_scope": "decoded field text; not file byte offsets"}
            result.append({"passage_codepoints": [start, end], "text": part["text"],
                           "origin": origin})
            start = end
        require(start == len(text), "source_parts_mismatch")
        return result

    def _load_candidates(self, request, source, packet):
        rows = []
        if source["kind"] == "lab90_saved":
            saved = json.loads(read_bound(self.root, source["file"], "source_hash_mismatch"))
            require(saved["request"] == source["expected_request"]
                    and saved["status"] == source["expected_status"]
                    and saved.get("history") == source["history"], "source_request_mismatch")
            relative = "requests/" + Path(source["file"]["path"]).name
            require(any(r["path"] == relative and r["status"] == saved["status"]
                        for r in self.report["requests"]), "source_request_mismatch")
            require(saved["request"]["pipeline_id"] == self.report["pipeline_id"],
                    "source_request_mismatch")
            packet["source_binding"] = {"request_file": source["file"], "report": self.sources["report"],
                                        "original_request": saved["request"], "history": saved.get("history")}
            if saved["status"] == "rejected":
                packet.update(status="retrieval_rejected", detail=saved.get("code", "rejected"))
                return rows
            if saved["history"]["historical"]:
                packet.update(status="historical_source", detail="saved historical view is disabled")
                return rows
            view = saved["common_view"]
            descriptor = view["descriptor"]
            require(identity(descriptor) == view["view_id"]
                    == saved["request"]["dense_view_id"], "source_view_mismatch")
            for a, b in (("index_id", "index_id"), ("policy_id", "policy_id"),
                         ("actor_id", "actor_id"), ("space_id", "dense_space_id")):
                require(descriptor[a] == saved["request"][b], "source_view_mismatch")
            candidates = view["candidates"]
            require(descriptor["candidates"] == [
                {k: c[k] for k in ("doc_id", "record_sha256", "text_sha256")} for c in candidates
            ], "source_view_mismatch")
            visible = {c["doc_id"]: c for c in candidates}
            require(len(visible) == len(candidates), "source_view_mismatch")
            require(len({f["doc_id"] for f in saved["final"]}) == len(saved["final"]),
                    "source_view_mismatch")
            for i, final in enumerate(saved["final"]):
                require(final["doc_id"] in visible, "source_view_mismatch")
                c = visible[final["doc_id"]]
                require(all(c[k] == final[k] for k in ("record_sha256", "text_sha256"))
                        and c["provenance"] == final["source"]
                        and sha(c["search_text"].encode("utf-8")) == c["text_sha256"],
                        "source_view_mismatch")
                provenance = final["source"]
                if c["source_kind"] == "toy_text":
                    record_id, revision = provenance["doc_id"], provenance["revision"]
                    require(provenance["text"] == c["search_text"], "source_view_mismatch")
                    pointer = f"/final/{i}/source/text"
                else:
                    require(c["source_kind"] == "lab87_chunk"
                            and provenance["search_text"] == c["search_text"], "source_view_mismatch")
                    record_id = final["doc_id"]
                    revision = provenance["descriptor"]["source"]["source_revision"]
                    pointer = f"/final/{i}/source/search_text"
                rows.append({"record_id": record_id, "source_revision": revision,
                             "text": c["search_text"], "text_sha256": c["text_sha256"],
                             "record_sha256": c["record_sha256"],
                             "saved_final_position": i, "saved_source_kind": c["source_kind"],
                             "view_id": view["view_id"],
                             "parts": self._parts(c["search_text"], final["source_parts"],
                                                  source["file"], pointer)})
        else:
            require(source["kind"] == "authored", "unknown_source_kind")
            packet["source_binding"] = {
                "corpus": frozen_binding("authored-corpus.json", self.root),
                "order_origin": source["order_origin"], "source_revision": source["source_revision"],
                "history": source["history"]}
            groups = set(self.corpus["actors"].get(request["actor_id"], []))
            for record_id in source["record_ids"]:
                matches = [(i, r) for i, r in enumerate(self.corpus["records"]) if r["record_id"] == record_id]
                require(len(matches) == 1, "source_identity_mismatch")
                i, record = matches[0]
                if not groups.intersection(record["allow_groups"]):
                    packet["permission_exclusions"].append({"record_id": record_id, "reason": "not_visible"})
                    continue
                text = record["text"]
                parts = [{"kind": "authored_text", "text": text, **text_range(text, 0, len(text))}]
                rows.append({"record_id": record_id, "source_revision": record["source_revision"],
                             "text": text, "text_sha256": sha(text.encode("utf-8")),
                             "record_sha256": identity(record), "origin": record["origin"],
                             "parts": self._parts(text, parts, packet["source_binding"]["corpus"],
                                                  f"/records/{i}/text")})
        require(len(rows) <= self.config["limits"]["candidate_records"], "too_many_candidates")
        for i, row in enumerate(rows, 1):
            row["id"] = f"E{i:02}"
        return rows

    def encode(self, question, records):
        evidence = [{k: r[k] for k in self.template["evidence_fields"]} for r in records]
        user = json.dumps({"question": question, "evidence": evidence},
                          ensure_ascii=False, indent=2, allow_nan=False)
        messages = [{"role": "system", "content": self.template["system"]},
                    {"role": "user", "content": user}]
        rendered = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        encoded = self.tokenizer(rendered, add_special_tokens=False, truncation=False,
                                 padding=False, return_attention_mask=True)
        direct = self.tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True,
            enable_thinking=False, truncation=False, padding=False)
        require(encoded["input_ids"] == direct, "tokenizer_contract_mismatch")
        self.encoding_calls += 1
        return {"messages": messages, "rendered": rendered,
                "rendered_sha256": sha(rendered.encode("utf-8")),
                "input_ids": encoded["input_ids"], "attention_mask": encoded["attention_mask"],
                "input_tokens": len(encoded["input_ids"]), "direct_template_ids_equal": True}

    def _seal(self, packet):
        packet["packet_id"] = identity(packet)
        self.issued.add(packet["packet_id"])
        return packet

    def prepare(self, request):
        """Failures never issue a packet; blocked valid requests get an auditable packet."""
        source = self._validate_request(request)
        packet = {"schema_version": "grounded-packet-v1", "request": copy.deepcopy(request),
                  "contract_id": self.contract_id, "status": "ready", "detail": "",
                  "candidates": [], "registry": [], "permission_exclusions": [],
                  "packing_trials": [], "base_encoding": None, "encoding": None,
                  "generation_executed": False}
        rows = self._load_candidates(request, source, packet)
        if packet["status"] != "ready":
            return self._seal(packet)
        question = request["query"]
        require(0 < len(question.strip()) and len(question) <= self.config["limits"]["query_codepoints"],
                "request_schema", "query size")
        for text in [question] + [r["text"] for r in rows]:
            require(not any(0xD800 <= ord(c) <= 0xDFFF for c in text), "request_schema", "surrogate")
        packet["candidates"] = rows
        if not rows:
            packet.update(status="no_visible_evidence", detail="no permitted final evidence")
            return self._seal(packet)
        for label, text in [("query", question)] + [(r["id"], r["text"]) for r in rows]:
            if any(s in text for s in self.config["reserved_role_delimiters"]):
                packet.update(status="reserved_role_delimiter", detail=label)
                return self._seal(packet)
        require(all(len(r["text"]) <= self.config["limits"]["document_codepoints"] for r in rows),
                "document_size_limit")
        packet["base_encoding"] = self.encode(question, [])
        limit = request["input_token_limit"]
        if packet["base_encoding"]["input_tokens"] > limit:
            packet.update(status="base_input_over_budget", detail="base already exceeds input limit")
            return self._seal(packet)
        accepted = []
        for row in rows:
            encoded = self.encode(question, accepted + [row])
            fits = encoded["input_tokens"] <= limit
            packet["packing_trials"].append({
                "candidate_id": row["id"], "previous_ids": [r["id"] for r in accepted],
                "decision": "include" if fits else "exclude_over_budget", "encoding": encoded})
            if fits:
                accepted.append(row)
        if not accepted:
            packet.update(status="empty_after_budget", detail="no complete passage fits")
            return self._seal(packet)
        packet["registry"] = copy.deepcopy(accepted)
        packet["encoding"] = self.encode(question, accepted)
        require(packet["encoding"]["input_tokens"] <= limit, "internal_budget_mismatch")
        return self._seal(packet)

    def validate_packet(self, packet):
        require(isinstance(packet, dict), "packet_hash_mismatch")
        packet_id = packet.get("packet_id")
        require(packet_id in self.issued
                and identity({k: v for k, v in packet.items() if k != "packet_id"}) == packet_id
                and packet["contract_id"] == self.contract_id, "packet_hash_mismatch")

    def locate(self, row, quote, occurrence):
        starts, pos = [], 0
        while True:
            found = row["text"].find(quote, pos)
            if found < 0:
                break
            starts.append(found)
            pos = found + 1  # overlapping occurrences are deliberately retained
        require(occurrence <= len(starts), "citation_rejected", row["id"] + ": occurrence absent")
        start, end = starts[occurrence - 1], starts[occurrence - 1] + len(quote)
        parts = []
        for part in row["parts"]:
            a, b = part["passage_codepoints"]
            left, right = max(a, start), min(b, end)
            if left >= right:
                continue
            origin = part["origin"]
            text = row["text"][left:right]
            location = {"text": text, "passage_codepoints": [left, right], "kind": origin["kind"]}
            if origin["kind"] == "synthetic_separator":
                location["raw_coordinates"] = None
            elif origin["kind"] == "raw_file":
                norm, spec = self._raw_source(origin["source"])
                u, v = origin["normalized_codepoints"][0] + left - a, origin["normalized_codepoints"][0] + right - a
                require(norm["text"][u:v] == text, "source_parts_mismatch")
                location.update(file=spec, source=origin["source"], normalized_codepoints=[u, v],
                                raw_bytes=[norm["boundaries"][u], norm["boundaries"][v]],
                                normalization=origin["normalization"])
            else:
                location.update(file=origin["file"], json_pointer=origin["json_pointer"],
                                byte_scope=origin["byte_scope"], **text_range(row["text"], left, right))
            parts.append(location)
        require("".join(p["text"] for p in parts) == quote, "source_parts_mismatch")
        return {"evidence_id": row["id"], "record_id": row["record_id"],
                "source_revision": row["source_revision"], "text_sha256": row["text_sha256"],
                "quote": quote, "occurrence": occurrence, "matches_found": len(starts),
                **text_range(row["text"], start, end), "parts": parts,
                "support_status": "not_reviewed"}

    def check(self, packet, raw, event, envelope_request_id, envelope_packet_id):
        result = {"schema_version": "grounded-check-v1", "packet_id": packet.get("packet_id"),
                  "request_id": packet.get("request", {}).get("request_id"),
                  "event": event, "envelope_request_id": envelope_request_id,
                  "envelope_packet_id": envelope_packet_id,
                  "raw_bytes": len(raw), "raw_sha256": sha(raw),
                  "deliverable": False, "semantic_support": "not_reviewed",
                  "status": None, "checks": [], "citations": []}
        try:
            self.validate_packet(packet)
            require(envelope_request_id == packet["request"]["request_id"]
                    and envelope_packet_id == packet["packet_id"], "response_binding_rejected")
            result["checks"].append("packet_and_envelope_bound")
            require(isinstance(event, str) and event in
                    {"stop", "length", "refusal", "service_error", "incomplete", "not_requested"},
                    "response_input_rejected", "unknown terminal event")
            if packet["status"] != "ready":
                require(event == "not_requested" and raw == b"", "response_binding_rejected",
                        "blocked request must have no generation")
                result["status"] = packet["status"]
                return result
            require(event != "not_requested", "response_input_rejected", "ready request lacks event")
            require(len(raw) <= self.config["limits"]["response_utf8_bytes"],
                    "response_input_rejected", "response exceeds UTF8 byte limit")
            require(not raw.startswith(b"\xef\xbb\xbf"), "response_input_rejected", "BOM")
            try:
                text = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise Rejected("response_input_rejected", "invalid UTF8") from exc
            result["checks"].append("bounded_utf8")
            if event != "stop":
                result["status"] = {"length": "incomplete", "incomplete": "incomplete",
                                    "refusal": "refused", "service_error": "service_error"}[event]
                return result
            value = strict_response_json(text, self.config["limits"]["json_depth"])
            result["checks"].append("strict_json")
            error = next(self.validator.iter_errors(value), None)
            require(error is None, "schema_rejected", "" if error is None else
                    json.dumps({"path": list(error.absolute_path), "validator": error.validator},
                               ensure_ascii=False))
            result["checks"].append("schema")
            require(all(c["text"].strip() and all(q["quote"].strip() for q in c["citations"])
                        for c in value["claims"]) and all(s.strip() for s in value["limitations"]),
                    "business_rejected", "whitespace-only text")
            result["checks"].append("nonblank_text")
            result["parsed"] = value
            registry = {r["id"]: r for r in packet["registry"]}
            for i, claim in enumerate(value["claims"]):
                for j, citation in enumerate(claim["citations"]):
                    require(citation["evidence_id"] in registry, "citation_rejected",
                            f"claim {i}, citation {j}: evidence not in this packet")
                    located = self.locate(registry[citation["evidence_id"]], citation["quote"],
                                          int(citation["occurrence"]))
                    result["citations"].append({"claim_index": i, "citation_index": j, **located})
            result["checks"].append("all_citations_located")
            # Render plain text, never execute source/response HTML or Markdown.
            rendered, spans = "", []
            for i, claim in enumerate(value["claims"]):
                start = len(rendered)
                rendered += claim["text"]
                spans.append({"claim_index": i, **text_range(rendered, start, len(rendered))})
                rendered += " [" + ",".join(q["evidence_id"] for q in claim["citations"]) + "]\n"
            if value["limitations"]:
                rendered += "限制：" + "；".join(value["limitations"]) + "\n"
            result.update(status="needs_support_review", rendered_plaintext=rendered,
                          claim_spans=spans)
        except Rejected as exc:
            result.update(status=exc.code, detail=exc.detail)
        return result
