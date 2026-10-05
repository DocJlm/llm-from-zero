"""Author fully expanded inputs and independent literal expectations before Lab88 exists.

Only identities/serialization are computed here. No tokenizer, postings, BM25 or Lab87
execution is imported. Fractions and token boundaries below are hand-authored.
"""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/88-lexical-retrieval"
assert not LAB.exists(), "Never replace frozen fixtures"
LAB.mkdir()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(name, value, lines=False):
    if lines:
        text = "".join(json.dumps(row, ensure_ascii=True, allow_nan=False) + "\n" for row in value)
    else:
        text = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    (LAB / name).write_bytes(text.encode("utf-8"))


PROFILES = {"schema_version": "actor-profiles-v1", "actors": {
    "learner": {"groups": ["learner"]}, "teacher": {"groups": ["teacher"]}, "visitor": {"groups": []}}}
A1 = {"name": "course-lex-v1", "lexicon": ["学习率", "参数", "更新", "次数", "初值", "说明"],
      "han_range": [19968, 40959], "ascii_word": "[A-Za-z][A-Za-z0-9_]*",
      "ascii_number": "[0-9]+(?:\\.[0-9]+)?", "normalization": "ascii-lower-only", "others": "separator"}
A2 = copy.deepcopy(A1)
A2.update(name="course-lex-v2", lexicon=A1["lexicon"] + ["更新次数"])
SCORE = {"name": "positive-idf-bm25-v1", "k1": 1.2, "b": 0.75,
         "query_terms": "sorted-unique", "log": "natural", "tf_scale": "k1+1"}


def doc(doc_id, text, groups=("learner", "teacher"), revision="v1"):
    return {"doc_id": doc_id, "revision": revision, "text": text, "allow_groups": list(groups)}


MAIN = [doc("D1", "更新次数"), doc("D2", "更新，更新，更新次数"),
        doc("D3", "学习率初值"), doc("D4", "更新说明说明说明")]
scenarios, expected = [], {}


def request_ids(snapshot, profiles, analyzer, scoring, actor, records=None, index_id=None, policy_id=None):
    """Serialization-only implementation of the declared identity descriptor."""
    index_id = index_id or digest(snapshot)
    policy_id = policy_id or digest([{"doc_id": d["doc_id"], "allow_groups": d["allow_groups"]}
                                    for d in sorted(snapshot["documents"], key=lambda d: d["doc_id"])])
    if records is None:
        groups = set(profiles["actors"][actor]["groups"])
        records = [{"doc_id": d["doc_id"], "record_sha256": digest(d),
                    "payload_sha256": sha(d["text"].encode("utf-8"))}
                   for d in snapshot["documents"] if groups.intersection(d["allow_groups"])]
    descriptor = {"schema_version": "lexical-view-v1", "index_id": index_id, "policy_id": policy_id,
                  "profiles_id": digest(profiles), "actor_id": actor, "analyzer": analyzer,
                  "scoring": scoring, "field": "search_text", "empty_documents": "exclude_from_statistics",
                  "statistical_unit": "record", "candidates": sorted(records, key=lambda d: d["doc_id"])}
    return {"index_id": index_id, "policy_id": policy_id, "retrieval_id": digest(descriptor)}


def scenario(name, documents, query, expectation, actor="learner", analyzer=None, scoring=None, top_k=50, revision="v1"):
    inp = {"snapshot": {"schema_version": "lexical-toy-corpus-v1", "collection_id": "lexical-toy",
                        "revision": revision, "documents": copy.deepcopy(documents)},
           "profiles": copy.deepcopy(PROFILES), "analyzer": copy.deepcopy(analyzer or A1),
           "scoring": copy.deepcopy(scoring or SCORE)}
    ids = request_ids(**inp, actor=actor)
    row = {"case_id": name, "input": inp,
           "request": {"actor_id": actor, "query": query, **ids, "top_k": top_k}}
    scenarios.append(row)
    expected[name] = expectation
    return row


def hand(term, argument, factor):
    return {"term": term, "idf_log_argument": argument, "tf_factor": factor}


main_expect = {"status": "ok", "N": 4, "total_length": 12, "average_length": 3,
    "lengths": {"D1": 2, "D2": 4, "D3": 2, "D4": 4},
    "df": {"更新": 3, "次数": 2, "学习率": 1, "初值": 1, "说明": 1},
    "cf": {"更新": 5, "次数": 2, "学习率": 1, "初值": 1, "说明": 3},
    "ranked_ids": ["D1", "D2", "D4"], "top_ids": ["D1", "D2", "D4"],
    "hand_scores": {
        "D1": [hand("更新", [10, 7], [22, 19]), hand("次数", [2, 1], [22, 19])],
        "D2": [hand("更新", [10, 7], [22, 15]), hand("次数", [2, 1], [22, 25])],
        "D4": [hand("更新", [10, 7], [22, 25])]}}
base = scenario("main", MAIN, "更新次数", copy.deepcopy(main_expect))
scenario("query-repeat", MAIN, "更新更新次数", copy.deepcopy(main_expect))
scenario("query-reordered", MAIN, "次数更新", copy.deepcopy(main_expect))
scenario("top-one", MAIN, "更新次数", {**copy.deepcopy(main_expect), "top_ids": ["D1"]}, top_k=1)
scenario("unknown-terms", MAIN, "风速", {"status": "no_match", "N": 4, "ranked_ids": [], "top_ids": []})
scenario("empty-query", MAIN, " \t!?😀", {"status": "empty_query", "N": 4, "ranked_ids": [], "top_ids": []})
scenario("ties-input-reversed", [doc("D-B", "更新"), doc("D-A", "更新")], "更新",
         {"status": "ok", "N": 2, "total_length": 2, "df": {"更新": 2}, "cf": {"更新": 2},
          "ranked_ids": ["D-A", "D-B"], "top_ids": ["D-A"],
          "hand_scores": {d: [hand("更新", [6, 5], [1, 1])] for d in ["D-A", "D-B"]}}, top_k=1)
scenario("empty-corpus", [], "", {"status": "no_searchable_documents", "N": 0, "allowed_count": 0,
                                "excluded_empty": [], "ranked_ids": [], "top_ids": []})
scenario("all-empty-documents", [doc("D-E", "!? 😀")], "更新",
         {"status": "no_searchable_documents", "N": 0, "allowed_count": 1,
          "excluded_empty": ["D-E"], "ranked_ids": [], "top_ids": []})
scenario("some-empty-documents", [doc("D-E", "!?"), doc("D-A", "更新")], "更新",
         {"status": "ok", "N": 1, "allowed_count": 2, "excluded_empty": ["D-E"], "total_length": 1,
          "ranked_ids": ["D-A"], "top_ids": ["D-A"], "hand_scores": {"D-A": [hand("更新", [4, 3], [1, 1])]}})
scenario("substring-miss", [doc("D-A", "学习率")], "学习",
         {"status": "no_match", "N": 1, "ranked_ids": [], "top_ids": []})
for name, texts, query in [("language-symbol-loss", ["C++", "C#"], "C++"),
                           ("negative-sign-loss", ["0.1", "-0.1"], "-0.1")]:
    scenario(name, [doc("D-A", texts[0]), doc("D-B", texts[1])], query,
             {"status": "ok", "N": 2, "ranked_ids": ["D-A", "D-B"], "top_ids": ["D-A", "D-B"]})

private_before = [doc("P1", "更新"), doc("P2", "次数"), doc("H", "更新更新", ("teacher",))]
private_after = [doc("P1", "更新"), doc("P2", "次数"), doc("H", "说明说明说明说明", ("teacher",), "v2")]
learner_expect = {"status": "ok", "N": 2, "total_length": 2, "average_length": 1,
                  "df": {"更新": 1, "次数": 1}, "ranked_ids": ["P1"], "top_ids": ["P1"],
                  "hand_scores": {"P1": [hand("更新", [2, 1], [1, 1])]}}
old_private = scenario("private-before-learner", private_before, "更新", copy.deepcopy(learner_expect))
scenario("private-after-learner", private_after, "更新", copy.deepcopy(learner_expect), revision="v2")
scenario("private-before-teacher", private_before, "更新",
         {"status": "ok", "N": 3, "total_length": 4, "df": {"更新": 2, "次数": 1},
          "ranked_ids": ["H", "P1"], "top_ids": ["H", "P1"],
          "hand_scores": {"P1": [hand("更新", [8, 5], [88, 79])], "H": [hand("更新", [8, 5], [88, 73])]}},
         actor="teacher")
scenario("private-after-teacher", private_after, "更新",
         {"status": "ok", "N": 3, "total_length": 6, "df": {"更新": 1, "次数": 1, "说明": 1},
          "ranked_ids": ["P1"], "top_ids": ["P1"],
          "hand_scores": {"P1": [hand("更新", [8, 3], [44, 35])]}}, actor="teacher", revision="v2")
revoked = [doc("P1", "更新", (), "v1"), doc("P2", "次数"), doc("H", "更新更新", ("teacher",))]
revoked_row = scenario("access-revoked", revoked, "更新",
         {"status": "no_match", "N": 1, "df": {"次数": 1}, "ranked_ids": [], "top_ids": []}, revision="acl-v2")
scenario("visitor", MAIN, "更新", {"status": "no_searchable_documents", "N": 0, "allowed_count": 0,
                                "ranked_ids": [], "top_ids": []}, actor="visitor")
scenario("analyzer-v2", MAIN, "更新", {"status": "ok", "N": 4, "total_length": 10,
         "lengths": {"D1": 1, "D2": 3, "D3": 2, "D4": 4}, "ranked_ids": ["D2", "D4"], "top_ids": ["D2", "D4"],
         "hand_scores": {"D2": [hand("更新", [2, 1], [220, 169])], "D4": [hand("更新", [2, 1], [110, 137])]}}, analyzer=A2)
length_docs = [doc("A-long", "更新说明说明说明"), doc("B-short", "更新")]
for name, b, k1, order, factors in [
    ("length-default", 0.75, 1.2, ["B-short", "A-long"], {"B-short": [110, 83], "A-long": [110, 137]}),
    ("length-b-zero", 0, 1.2, ["A-long", "B-short"], {"B-short": [1, 1], "A-long": [1, 1]}),
    ("length-b-one", 1, 1.2, ["B-short", "A-long"], {"B-short": [55, 37], "A-long": [55, 73]}),
    ("length-k1-zero", 0.75, 0, ["A-long", "B-short"], {"B-short": [1, 1], "A-long": [1, 1]}),
]:
    scenario(name, length_docs, "更新", {"status": "ok", "N": 2, "total_length": 5, "average_length": 2.5,
             "ranked_ids": order, "top_ids": order,
             "hand_scores": {d: [hand("更新", [6, 5], f)] for d, f in factors.items()}},
             scoring={**SCORE, "b": b, "k1": k1})

analysis, analysis_expected = [], {}
analysis_specs = [
    ("a01", "更新次数", [("更新",0,2),("次数",2,4)]),
    ("a02", "更新，更新，更新次数", [("更新",0,2),("更新",3,5),("更新",6,8),("次数",8,10)]),
    ("a03", "学习率初值", [("学习率",0,3),("初值",3,5)]),
    ("a04", "更新说明说明说明", [("更新",0,2),("说明",2,4),("说明",4,6),("说明",6,8)]),
    ("a05", "GPU-2 学习率0.1", [("gpu",0,3),("2",4,5),("学习率",6,9),("0.1",9,12)]),
    ("a06", "gpu_2", [("gpu_2",0,5)]),
    ("a07", "更，新", [("更",0,1),("新",2,3)]),
    ("a08", "学习率", [("学习率",0,3)]), ("a09", "学习", [("学",0,1),("习",1,2)]),
    ("a10", "C++ C#", [("c",0,1),("c",4,5)]),
    ("a11", "0.1 -0.1", [("0.1",0,3),("0.1",5,8)]),
    ("a12", "1e-3", [("1",0,1),("e",1,2),("3",3,4)]),
    ("a13", "é e\u0301 ＧＰＵ 😀", [("e",2,3)]),
    ("a14", "😀更新", [("更新",1,3)]),
    ("a15", "机器学习", [("机",0,1),("器",1,2),("学",2,3),("习",3,4)]),
    ("a16", "新", [("新",0,1)]), ("a17", "更新次数", [("更新次数",0,4)]),
    ("a18", "01 1", [("01",0,2),("1",3,4)]), ("a19", " \t\n!?", []),
    ("a20", "参数参数量", [("参数",0,2),("参数",2,4),("量",4,5)]),
    ("a21", "_GPU", [("gpu",1,4)]),
]
for name, text, triples in analysis_specs:
    analysis.append({"case_id": name, "analyzer": copy.deepcopy(A2 if name == "a17" else A1), "text": text})
    analysis_expected[name] = [{"term": term, "start": start, "end": end, "surface": text[start:end]}
                               for term, start, end in triples]

invalid = []
invalid_expected = {}


def bad(name, operation, payload, code, baseline=None):
    invalid.append({"case_id": name, "baseline": copy.deepcopy(baseline or base),
                    "operation": operation, "payload": copy.deepcopy(payload)})
    invalid_expected[name] = code


for key, value, code in [
    ("top_k", True, "invalid_top_k"), ("top_k", 0, "invalid_top_k"), ("top_k", -1, "invalid_top_k"),
    ("top_k", 1.5, "invalid_top_k"), ("top_k", 51, "invalid_top_k"),
    ("query", 7, "invalid_query"), ("query", "\ud800", "invalid_unicode"),
    ("query", "更" * 1025, "query_too_long"), ("actor_id", "stranger", "unknown_actor"),
    ("index_id", "0"*64, "stale_index"), ("policy_id", "0"*64, "stale_index"),
    ("retrieval_id", "0"*64, "stale_retrieval"),
]:
    bad(f"q{len(invalid)+1:02}", "search", {**base["request"], key: value}, code)
bad("query-groups", "search", {**base["request"], "groups": ["teacher"]}, "invalid_query")
bad("query-missing", "search", {k:v for k,v in base["request"].items() if k != "query"}, "invalid_query")
bad("cross-actor-view", "search", {**base["request"], "actor_id": "teacher"}, "stale_retrieval")
bad("old-request-after-revoke", "search", old_private["request"], "stale_index", revoked_row)
for name, key, value in [("negative-k1","k1",-0.1),("huge-k1","k1",101),("bool-k1","k1",True),
                         ("negative-b","b",-0.1),("huge-b","b",1.1),("bool-b","b",False),
                         ("string-k1","k1","1.2"),("unknown-score","extra",1)]:
    bad(name, "replace_scoring", {**SCORE, key: value}, "invalid_scoring")
for name, changes in [("duplicate-word", {"lexicon":["更新","更新"]}),
                       ("empty-word", {"lexicon":[""]}), ("ascii-word", {"lexicon":["GPU"]}),
                       ("long-word", {"lexicon":["更"*17]}), ("unknown-analyzer", {"extra":1}),
                       ("wrong-ascii-rule", {"ascii_word":"\\w+"})]:
    bad(name, "replace_analyzer", {**A1, **changes}, "invalid_analyzer")
for name, documents, code in [
    ("duplicate-doc", [doc("D1","更新"),doc("D1","次数")], "duplicate_document"),
    ("nonstring-text", [doc("D1",7)], "invalid_document"),
    ("surrogate-text", [doc("D1","\ud800")], "invalid_unicode"),
    ("unknown-group", [doc("D1","更新",("admin",))], "invalid_access"),
    ("long-document", [doc("D1","更"*65537)], "document_too_long"),
]:
    bad(name, "replace_snapshot", {**base["input"]["snapshot"], "documents":documents}, code)
bad("extra-snapshot", "replace_snapshot", {**base["input"]["snapshot"], "extra":1}, "invalid_snapshot")
for name, raw, code in [
    ("json-duplicate", '{"query":"更新","query":"次数"}', "duplicate_json_key"),
    ("json-nan", '{"k1":NaN}', "nonfinite_json"),
    ("json-infinity", '{"k1":Infinity}', "nonfinite_json"),
    ("json-overflow", '{"k1":1e400}', "nonfinite_json"),
    ("json-syntax", '{"query":}', "invalid_json"),
]:
    bad(name, "decode", raw, code)
bad("changed-lab87-binding", "binding", {"path":"labs/87-traceable-index/index.py",
                                      "replacement_suffix":"\n# simulated changed byte\n"}, "binding_mismatch")

bindings = []
lab87 = ROOT / "labs/87-traceable-index"
report = json.loads((lab87 / "results/reference-v1/report.json").read_text(encoding="utf-8"))
report_files = {row["path"]:row for row in report["artifacts"]}
paths = ["index.py","location.schema.json","source-manifest.json","profiles.json","requirements.txt",
         "results/reference-v1/report.json","results/reference-v1/active.json"]
for stage in ["S0","S1","S2","S3"]:
    paths += [f"results/reference-v1/stages/{stage}/index.json",
              f"results/reference-v1/stages/{stage}/candidate-pools.json"]
for relative in paths:
    path = lab87 / relative
    raw = path.read_bytes()
    if relative.startswith("results/reference-v1/") and not relative.endswith("/report.json"):
        old = report_files[relative.removeprefix("results/reference-v1/")]
        assert len(raw) == old["bytes"] and sha(raw) == old["sha256"], relative
    bindings.append({"path":path.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":sha(raw)})
upstream_profiles = json.loads((lab87 / "profiles.json").read_text(encoding="utf-8"))
assert upstream_profiles == PROFILES
lab_cases, lab_expected = [], {}
for stage in ["S0","S1","S2","S3"]:
    snapshot = json.loads((lab87 / f"results/reference-v1/stages/{stage}/index.json").read_text(encoding="utf-8"))
    pools = json.loads((lab87 / f"results/reference-v1/stages/{stage}/candidate-pools.json").read_text(encoding="utf-8"))
    assert digest({k:v for k,v in snapshot.items() if k!="index_id"}) == snapshot["index_id"]
    for actor in ["learner","teacher","visitor"]:
        name = f"{stage}-{actor}"
        # Inherit already-verified candidate IDs, rather than running Lab87 again.
        allowed = set(pools[actor]["chunk_ids"])
        records = [{"doc_id":row["chunk_id"],"record_sha256":digest(row),"payload_sha256":row["payload_sha256"]}
                   for row in snapshot["chunks"] if row["chunk_id"] in allowed]
        ids = request_ids(snapshot, PROFILES, A1, SCORE, actor, records,
                          snapshot["index_id"], snapshot["policy_id"])
        lab_cases.append({"case_id":name,"stage":stage,"analyzer":copy.deepcopy(A1),"scoring":copy.deepcopy(SCORE),
                          "request":{"actor_id":actor,"query":"学习率","top_k":50,**ids}})
        lab_expected[name] = {"allowed_ids":pools[actor]["chunk_ids"],"N":len(allowed),
                             "status":"no_searchable_documents" if actor=="visitor" else "ok",
                             "forbidden_source_doc_ids":[] if stage=="S0" and actor=="teacher" else ["MIRROR-C01"],
                             "c01_revision":"card-v1" if stage=="S0" else "card-v2",
                             "origin":"candidate IDs inherited from Lab87 actual saved pools; N manually checked nonempty titles; no new ranking expected"}

write("config.json", {"analyzers":{"v1":A1,"v2":A2},"scoring":SCORE,"profiles":PROFILES})
write("scenarios.jsonl", scenarios, lines=True)
write("analysis-inputs.jsonl", analysis, lines=True)
write("invalid-inputs.jsonl", invalid, lines=True)
write("lab87-inputs.json", {"bindings":bindings,"default_stage":"S3","cases":lab_cases})
write("expectations.json", {"authorship":"literal manual boundaries, counts, fractions and expected statuses before Lab88 implementation",
                           "arithmetic_prior_evidence":"Main fractions were already checked in the separate authored formula probe; not a new independent model result.",
                           "scenarios":expected,"analysis":analysis_expected,"invalid":invalid_expected,
                           "lab87":lab_expected,"comparison_pairs":[
                               {"before":"private-before-learner","after":"private-after-learner",
                                "same":["statistics","scores"],"different":["index_id","retrieval_id"]},
                               {"before":"query-repeat","after":"main","same":["statistics","scores"]},
                               {"before":"query-reordered","after":"main","same":["statistics","scores"]}]})
print(json.dumps({"scenarios":len(scenarios),"analysis_cases":len(analysis),"invalid_cases":len(invalid),
                  "lab87_cases":len(lab_cases),"bound_upstream_files":len(bindings),
                  "implementation_exists":(LAB/"retrieval.py").exists()},ensure_ascii=False))
