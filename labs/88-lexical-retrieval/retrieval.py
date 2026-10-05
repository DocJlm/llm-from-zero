"""Original CPU lexical retrieval, fixed snapshots, explicit per-actor statistics.

No models, network, execution of source fences or ranking from expectations.
The CLI copies fixture bytes for provenance; only tests interpret expectations.json.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORD = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
REQUEST_KEYS = {"actor_id", "query", "index_id", "policy_id", "retrieval_id", "top_k"}
ANALYZER_CONSTANTS = {"han_range": [19968, 40959], "ascii_word": WORD.pattern,
                      "ascii_number": NUMBER.pattern, "normalization": "ascii-lower-only", "others": "separator"}
SCORING_CONSTANTS = {"name": "positive-idf-bm25-v1", "query_terms": "sorted-unique",
                     "log": "natural", "tf_scale": "k1+1"}
UNCHANGED = object()


class RetrievalRejected(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code + (": " + detail if detail else ""))
        self.code, self.detail = code, detail


def require(condition, code, detail=""):
    if not condition:
        raise RetrievalRejected(code, detail)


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


def reject_constant(value):
    raise RetrievalRejected("nonfinite_json", value)


def finite_tree(value):
    if isinstance(value, float):
        require(math.isfinite(value), "nonfinite_json")
    elif isinstance(value, dict):
        for item in value.values():
            finite_tree(item)
    elif isinstance(value, list):
        for item in value:
            finite_tree(item)


def decode_json(text):
    try:
        result = json.loads(text, object_pairs_hook=strict_pairs, parse_constant=reject_constant)
    except (ValueError, TypeError) as exc:
        raise RetrievalRejected("invalid_json", str(exc)) from exc
    finite_tree(result)  # also catches syntactically valid 1e400 converted to float infinity
    return result


def read_json(path):
    try:
        return decode_json(Path(path).read_bytes().decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise RetrievalRejected("invalid_utf8", str(exc)) from exc


def read_lines(path):
    return [decode_json(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Escaped surrogates in intentionally invalid fixtures remain representable.
    text = json.dumps(value, ensure_ascii=True, indent=2, allow_nan=False) + "\n"
    with path.open("xb") as stream:
        stream.write(text.encode("utf-8"))


def check_text(value, error, maximum=None, too_long=None, nonempty=False):
    require(isinstance(value, str), error)
    require(not nonempty or bool(value), error)
    require(not any(0xD800 <= ord(ch) <= 0xDFFF for ch in value), "invalid_unicode")
    if maximum is not None:
        require(len(value) <= maximum, too_long or error)


def validate_analyzer(config):
    require(isinstance(config, dict) and set(config) == {*ANALYZER_CONSTANTS, "name", "lexicon"}, "invalid_analyzer")
    check_text(config["name"], "invalid_analyzer", 128, nonempty=True)
    require(all(config[k] == v for k, v in ANALYZER_CONSTANTS.items()), "invalid_analyzer")
    words = config["lexicon"]
    require(isinstance(words, list) and len(words) <= 128, "invalid_analyzer")
    require(all(isinstance(w, str) and 1 <= len(w) <= 16 and all("\u4e00" <= c <= "\u9fff" for c in w)
                for w in words), "invalid_analyzer")
    require(len(set(words)) == len(words), "invalid_analyzer")
    return copy.deepcopy(config)


def validate_scoring(config):
    require(isinstance(config, dict) and set(config) == {*SCORING_CONSTANTS, "k1", "b"}, "invalid_scoring")
    require(all(config[k] == v for k, v in SCORING_CONSTANTS.items()), "invalid_scoring")
    for key, upper in [("k1", 100), ("b", 1)]:
        value = config[key]
        require(type(value) in (int, float) and 0 <= value <= upper and math.isfinite(value), "invalid_scoring")
    return copy.deepcopy(config)


def analyze(text, config):
    config = validate_analyzer(config)
    check_text(text, "invalid_text", 65536, "document_too_long")
    lexicon = sorted(config["lexicon"], key=lambda word: (-len(word), word))
    tokens, offset = [], 0
    while offset < len(text):
        char = text[offset]
        if "\u4e00" <= char <= "\u9fff":
            surface = next((word for word in lexicon if text.startswith(word, offset)), char)
            term = surface
        elif ("a" <= char <= "z") or ("A" <= char <= "Z"):
            surface = WORD.match(text, offset).group()
            term = surface.lower()  # this branch contains only ASCII
        elif "0" <= char <= "9":
            surface = NUMBER.match(text, offset).group()
            term = surface
        else:
            offset += 1
            continue
        end = offset + len(surface)
        tokens.append({"term": term, "start": offset, "end": end, "surface": surface})
        offset = end
    return tokens


def validate_profiles(profiles):
    require(isinstance(profiles, dict) and set(profiles) == {"schema_version", "actors"}
            and profiles["schema_version"] == "actor-profiles-v1", "invalid_profiles")
    actors = profiles["actors"]
    require(isinstance(actors, dict) and 0 < len(actors) <= 64, "invalid_profiles")
    for actor, row in actors.items():
        check_text(actor, "invalid_profiles", 128, nonempty=True)
        require(isinstance(row, dict) and set(row) == {"groups"} and isinstance(row["groups"], list)
                and len(row["groups"]) <= 32, "invalid_profiles")
        for group in row["groups"]:
            check_text(group, "invalid_profiles", 128, nonempty=True)
        require(len(set(row["groups"])) == len(row["groups"]), "invalid_profiles")
    return copy.deepcopy(profiles)


class ToyCorpus:
    def __init__(self, snapshot, profiles):
        profiles = validate_profiles(profiles)
        require(isinstance(snapshot, dict) and set(snapshot) ==
                {"schema_version", "collection_id", "revision", "documents"}
                and snapshot["schema_version"] == "lexical-toy-corpus-v1", "invalid_snapshot")
        for key in ["collection_id", "revision"]:
            check_text(snapshot[key], "invalid_snapshot", 128, nonempty=True)
        documents = snapshot["documents"]
        require(isinstance(documents, list) and len(documents) <= 1024, "invalid_snapshot")
        all_groups = {group for row in profiles["actors"].values() for group in row["groups"]}
        seen, total = set(), 0
        for row in documents:
            require(isinstance(row, dict) and set(row) == {"doc_id", "revision", "text", "allow_groups"}, "invalid_document")
            for key in ["doc_id", "revision"]:
                check_text(row[key], "invalid_document", 128, nonempty=True)
            require(row["doc_id"] not in seen, "duplicate_document")
            seen.add(row["doc_id"])
            check_text(row["text"], "invalid_document", 65536, "document_too_long")
            total += len(row["text"])
            groups = row["allow_groups"]
            require(isinstance(groups, list) and all(isinstance(g, str) for g in groups), "invalid_access")
            require(len(groups) == len(set(groups)) and set(groups) <= all_groups, "invalid_access")
        require(total <= 1048576, "corpus_too_long")
        self.snapshot, self.profiles = copy.deepcopy(snapshot), profiles
        self.index_id = identity(snapshot)
        self.policy_id = identity([{"doc_id": d["doc_id"], "allow_groups": d["allow_groups"]}
                                   for d in sorted(documents, key=lambda row: row["doc_id"])])

    def candidates(self, actor, query="", request=None):
        if request is not None:
            require(request["index_id"] == self.index_id and request["policy_id"] == self.policy_id, "stale_index")
        require(actor in self.profiles["actors"], "unknown_actor")
        groups = set(self.profiles["actors"][actor]["groups"])
        rows = []
        for doc in self.snapshot["documents"]:
            if groups.intersection(doc["allow_groups"]):
                rows.append({"doc_id": doc["doc_id"], "search_text": doc["text"],
                             "record_sha256": identity(doc), "payload_sha256": sha(doc["text"].encode("utf-8")),
                             "provenance": {"collection_id": self.snapshot["collection_id"],
                                            "doc_id": doc["doc_id"], "source_revision": doc["revision"]}})
        return rows


def verify_bindings(manifest, root=ROOT):
    root = Path(root).resolve()
    for row in manifest["bindings"]:
        path = (root / row["path"]).resolve()
        require(path.is_relative_to(root) and path.is_file(), "binding_mismatch", row["path"])
        raw = path.read_bytes()
        require(len(raw) == row["bytes"] and sha(raw) == row["sha256"], "binding_mismatch", row["path"])


class Lab87Corpus:
    """Read-only restoration of specifically bound teaching snapshots, not arbitrary JSON."""
    def __init__(self, manifest, stage=None, root=ROOT):
        root = Path(root).resolve()
        verify_bindings(manifest, root)  # includes source code and its import-time schema
        stage = stage or manifest["default_stage"]
        require(stage in {"S0", "S1", "S2", "S3"}, "invalid_stage")
        base = root / "labs/87-traceable-index"
        spec = importlib.util.spec_from_file_location("_lab87_for_lexical_demo", base / "index.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.versions = module.runtime_versions()
        snapshot = read_json(base / f"results/reference-v1/stages/{stage}/index.json")
        require(identity({k: v for k, v in snapshot.items() if k != "index_id"}) == snapshot["index_id"],
                "binding_mismatch", "snapshot descriptor")
        if stage == manifest["default_stage"]:
            active = read_json(base / "results/reference-v1/active.json")
            require(active == {"stage": stage, "index_id": snapshot["index_id"], "policy_id": snapshot["policy_id"]},
                    "binding_mismatch", "active pointer")
        self.profiles = validate_profiles(read_json(base / "profiles.json"))
        self.engine = module.Engine(read_json(base / "source-manifest.json"), self.profiles)
        self.engine.active = copy.deepcopy(snapshot)
        self.snapshot, self.stage = snapshot, stage
        self.index_id, self.policy_id = snapshot["index_id"], snapshot["policy_id"]
        self.module = module

    def candidates(self, actor, query="", request=None):
        request = {"actor_id": actor, "query": query,
                   "index_id": self.index_id if request is None else request["index_id"],
                   "policy_id": self.policy_id if request is None else request["policy_id"]}
        try:
            allowed = self.engine.candidates(request)
        except self.module.IndexRejected as exc:
            raise RetrievalRejected(exc.code, exc.detail) from exc
        return [{"doc_id": row["chunk_id"], "search_text": row["search_text"],
                 "record_sha256": identity(row), "payload_sha256": row["payload_sha256"],
                 "provenance": copy.deepcopy(row)} for row in allowed]


class Retriever:
    def __init__(self, corpus, analyzer, scoring):
        self.corpus = corpus
        self.analyzer = validate_analyzer(analyzer)
        self.scoring = validate_scoring(scoring)

    @classmethod
    def from_input(cls, value):
        require(isinstance(value, dict) and set(value) == {"snapshot", "profiles", "analyzer", "scoring"}, "invalid_input")
        return cls(ToyCorpus(value["snapshot"], value["profiles"]), value["analyzer"], value["scoring"])

    def state_signature(self):
        return identity({"snapshot": self.corpus.snapshot, "profiles": self.corpus.profiles,
                         "analyzer": self.analyzer, "scoring": self.scoring})

    def replace(self, *, snapshot=UNCHANGED, analyzer=UNCHANGED, scoring=UNCHANGED):
        # Validate all replacements before making a single change to active state.
        candidate_corpus = self.corpus
        if snapshot is not UNCHANGED:
            require(isinstance(self.corpus, ToyCorpus), "unsupported_replacement")
            candidate_corpus = ToyCorpus(snapshot, self.corpus.profiles)
        candidate_analyzer = validate_analyzer(self.analyzer if analyzer is UNCHANGED else analyzer)
        candidate_scoring = validate_scoring(self.scoring if scoring is UNCHANGED else scoring)
        self.corpus, self.analyzer, self.scoring = candidate_corpus, candidate_analyzer, candidate_scoring

    def view(self, actor, query="", request=None):
        candidates = sorted(self.corpus.candidates(actor, query, request), key=lambda row: row["doc_id"])
        require(len(candidates) <= 1024 and len({r["doc_id"] for r in candidates}) == len(candidates), "invalid_candidates")
        total_codepoints = 0
        for row in candidates:
            check_text(row["search_text"], "invalid_document", 65536, "document_too_long")
            total_codepoints += len(row["search_text"])
            require(sha(row["search_text"].encode("utf-8")) == row["payload_sha256"], "binding_mismatch")
        require(total_codepoints <= 1048576, "corpus_too_long")
        descriptor = {"schema_version": "lexical-view-v1", "index_id": self.corpus.index_id,
                      "policy_id": self.corpus.policy_id, "profiles_id": identity(self.corpus.profiles),
                      "actor_id": actor, "analyzer": copy.deepcopy(self.analyzer), "scoring": copy.deepcopy(self.scoring),
                      "field": "search_text", "empty_documents": "exclude_from_statistics", "statistical_unit": "record",
                      "candidates": [{k: row[k] for k in ["doc_id", "record_sha256", "payload_sha256"]} for row in candidates]}
        documents, postings, excluded, lengths = {}, {}, [], {}
        for row in candidates:
            occurrences = analyze(row["search_text"], self.analyzer)
            counts = dict(sorted(Counter(token["term"] for token in occurrences).items()))
            doc_id = row["doc_id"]
            documents[doc_id] = {**row, "occurrences": occurrences, "tf": counts, "length": len(occurrences)}
            if not occurrences:
                excluded.append(doc_id)
                continue
            lengths[doc_id] = len(occurrences)
            for term, count in counts.items():
                postings.setdefault(term, []).append({"doc_id": doc_id, "tf": count})
        n, total_length = len(lengths), sum(lengths.values())
        statistics = {"N": n, "total_length": total_length, "average_length": total_length / n if n else None,
                      "lengths": lengths, "df": {term: len(rows) for term, rows in sorted(postings.items())},
                      "cf": {term: sum(row["tf"] for row in rows) for term, rows in sorted(postings.items())}}
        return {"retrieval_id": identity(descriptor), "descriptor": descriptor, "allowed_count": len(candidates),
                "excluded_empty": excluded, "documents": documents, "statistics": statistics,
                "postings": dict(sorted(postings.items()))}

    def search(self, request, method="postings"):
        require(isinstance(request, dict) and set(request) == REQUEST_KEYS, "invalid_query")
        require(all(isinstance(request[k], str) for k in REQUEST_KEYS - {"top_k"}), "invalid_query")
        for key in REQUEST_KEYS - {"top_k"}:
            check_text(request[key], "invalid_query", 1024 if key == "query" else 128,
                       "query_too_long" if key == "query" else "invalid_query")
        require(type(request["top_k"]) is int and 1 <= request["top_k"] <= 50, "invalid_top_k")
        view = self.view(request["actor_id"], request["query"], request)
        require(request["retrieval_id"] == view["retrieval_id"], "stale_retrieval")
        occurrences = analyze(request["query"], self.analyzer)
        terms = sorted({row["term"] for row in occurrences})
        stats = view["statistics"]
        response = {"request": copy.deepcopy(request), "retrieval_id": view["retrieval_id"], "query_occurrences": occurrences,
                    "query_terms": terms, "unknown_terms": [term for term in terms if term not in view["postings"]],
                    "query_df": {term: stats["df"].get(term, 0) for term in terms}, "ranked": [], "top": []}
        visits = {"method": method, "posting_rows_visited": 0, "documents_visited": 0}
        require(method in {"postings", "scan"}, "invalid_method")
        if not stats["N"]:
            response["status"] = "no_searchable_documents"
        elif not terms:
            response["status"] = "empty_query"
        else:
            matched = set()
            if method == "postings":
                for term in terms:
                    for row in view["postings"].get(term, []):
                        visits["posting_rows_visited"] += 1
                        matched.add(row["doc_id"])
            else:
                for doc_id, row in view["documents"].items():
                    visits["documents_visited"] += 1
                    if any(row["tf"].get(term, 0) for term in terms):
                        matched.add(doc_id)
            ranked = [self.score(view["documents"][doc_id], terms, stats) for doc_id in sorted(matched)]
            ranked.sort(key=lambda row: (-row["score"], row["doc_id"]))
            response.update(status="ok" if ranked else "no_match", ranked=ranked, top=copy.deepcopy(ranked[:request["top_k"]]))
        return {"view": view, "response": response, "enumeration": visits}

    def score(self, doc, terms, stats):
        k1, b = self.scoring["k1"], self.scoring["b"]
        normalizer = 1 - b + b * doc["length"] / stats["average_length"]
        contributions = []
        for term in terms:
            frequency, df = doc["tf"].get(term, 0), stats["df"].get(term, 0)
            idf = math.log1p((stats["N"] - df + 0.5) / (df + 0.5)) if df else None
            factor = frequency * (k1 + 1) / (frequency + k1 * normalizer) if frequency else 0.0
            contributions.append({"term": term, "tf": frequency, "df": df, "idf": idf, "tf_factor": factor,
                                  "contribution": idf * factor if frequency else 0.0})
        return {"doc_id": doc["doc_id"], "record_sha256": doc["record_sha256"], "payload_sha256": doc["payload_sha256"],
                "provenance": copy.deepcopy(doc["provenance"]), "length": doc["length"], "length_normalizer": normalizer,
                "contributions": contributions, "score": math.fsum(row["contribution"] for row in contributions)}


def run_invalid(case, bindings, root=ROOT):
    retriever = Retriever.from_input(case["baseline"]["input"])
    before = retriever.state_signature()
    action, payload = case["operation"], case["payload"]
    trace = {}
    try:
        if action == "search":
            retriever.search(payload)
        elif action == "replace_snapshot":
            retriever.replace(snapshot=payload)
        elif action == "replace_analyzer":
            retriever.replace(analyzer=payload)
        elif action == "replace_scoring":
            retriever.replace(scoring=payload)
        elif action == "decode":
            decode_json(payload)
        elif action == "binding":
            with tempfile.TemporaryDirectory(prefix="llm-lab88-binding-") as temp:
                temporary = Path(temp).resolve()
                require(temporary.is_relative_to(Path(tempfile.gettempdir()).resolve()), "invalid_temporary_path")
                for row in bindings["bindings"]:
                    destination = (temporary / row["path"]).resolve()
                    require(destination.is_relative_to(temporary), "invalid_temporary_path")
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes((Path(root) / row["path"]).read_bytes())
                require(payload["path"] in {r["path"] for r in bindings["bindings"]}, "invalid_fault_target")
                target = (temporary / payload["path"]).resolve()
                require(target.is_relative_to(temporary), "invalid_temporary_path")
                old = target.read_bytes()
                changed = old + payload["replacement_suffix"].encode("utf-8")
                target.write_bytes(changed)
                trace = {"changed_copy": payload["path"], "before_sha256": sha(old), "after_sha256": sha(changed)}
                verify_bindings(bindings, temporary)
        else:
            raise RetrievalRejected("invalid_operation")
        result = {"status": "accepted", "error": None}
    except RetrievalRejected as exc:
        result = {"status": "rejected", "error": exc.code, "detail": exc.detail}
    after = retriever.state_signature()
    return {"case": copy.deepcopy(case), **result, "state_before": before, "state_after": after,
            "state_unchanged": before == after, "fault_trace": trace}


def paired_run(retriever, request):
    actual = retriever.search(request, "postings")
    scan = retriever.search(request, "scan")
    same = actual["view"] == scan["view"] and actual["response"] == scan["response"]
    require(same, "scan_disagreement")
    return actual, {"same_view_and_response": same, "postings": actual["enumeration"], "scan": scan["enumeration"],
                    "scope": "Two candidate enumeration paths share the analyzer and score function; not independent proof of the formula."}


def run(out):
    out = Path(out).resolve()
    require(not out.exists(), "output_exists", str(out))
    bindings = read_json(HERE / "lab87-inputs.json")
    verify_bindings(bindings)
    # Load verified upstream and check dependency versions before creating output.
    current = Lab87Corpus(bindings)
    scenarios = read_lines(HERE / "scenarios.jsonl")
    analysis_inputs = read_lines(HERE / "analysis-inputs.jsonl")
    invalid_inputs = read_lines(HERE / "invalid-inputs.jsonl")
    out.mkdir(parents=True)
    inputs = out / "inputs"
    inputs.mkdir()
    for source in sorted(HERE.iterdir()):
        if source.is_file() and source.suffix in {".py", ".json", ".jsonl", ".md", ".txt"}:
            (inputs / source.name).write_bytes(source.read_bytes())
    for row in bindings["bindings"]:
        target = inputs / "upstream" / row["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / row["path"]).read_bytes())
    write_json(out / "analysis-results.json", [{"input": row, "occurrences": analyze(row["text"], row["analyzer"])}
                                             for row in analysis_inputs])
    summaries = []
    for row in scenarios:
        actual, comparison = paired_run(Retriever.from_input(row["input"]), row["request"])
        folder = out / "toy" / row["case_id"]
        write_json(folder / "view.json", actual["view"])
        write_json(folder / "response.json", actual["response"])
        write_json(folder / "scan-comparison.json", comparison)
        summaries.append({"case_id": row["case_id"], "status": actual["response"]["status"],
                          "N": actual["view"]["statistics"]["N"], "matches": len(actual["response"]["ranked"])})
    upstream = []
    for row in bindings["cases"]:
        corpus = current if row["stage"] == bindings["default_stage"] else Lab87Corpus(bindings, row["stage"])
        actual, comparison = paired_run(Retriever(corpus, row["analyzer"], row["scoring"]), row["request"])
        folder = out / "lab87" / row["case_id"]
        write_json(folder / "view.json", actual["view"])
        write_json(folder / "response.json", actual["response"])
        write_json(folder / "scan-comparison.json", comparison)
        upstream.append({"case_id": row["case_id"], "status": actual["response"]["status"],
                         "N": actual["view"]["statistics"]["N"], "matches": len(actual["response"]["ranked"])})
    rejected = [run_invalid(row, bindings) for row in invalid_inputs]
    write_json(out / "invalid-results.json", rejected)
    artifacts = [{"path": path.relative_to(out).as_posix(), "bytes": path.stat().st_size, "sha256": sha(path.read_bytes())}
                 for path in sorted(out.rglob("*")) if path.is_file()]
    report = {"status": "offline_lexical_run_complete", "scope": "Original fixtures and bound Lab87 snapshots; no retrieval quality evaluation.",
              "model_calls": 0, "independent_review": "not_performed", "versions": current.versions,
              "analysis_cases": len(analysis_inputs), "toy_cases": summaries, "lab87_cases": upstream,
              "invalid_cases": len(rejected), "actual_rejections": sum(row["status"] == "rejected" for row in rejected),
              "actual_unchanged_states": sum(row["state_unchanged"] for row in rejected),
              "actual_faults": sum(bool(row["fault_trace"]) for row in rejected), "artifacts": artifacts}
    write_json(out / "report.json", report)
    return report


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error(option_string + " may only appear once")
        setattr(namespace, self.dest, values)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", required=True, action=Once)
    args = parser.parse_args(argv)
    try:
        report = run(args.out)
    except RetrievalRejected as exc:
        print(json.dumps({"status": "rejected", "error": exc.code, "detail": exc.detail}), file=sys.stderr)
        return 2
    print(json.dumps({key: report[key] for key in ["status", "analysis_cases", "invalid_cases",
                                                 "actual_rejections", "actual_unchanged_states"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
