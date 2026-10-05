"""Read-only validation of saved Lab91 artifacts; no tokenizer/model execution."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/91-grounded-answers"
OUT = LAB / "results/reference-v1"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def read(path):
    return json.loads(path.read_bytes())


def binding(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": sha(raw)}


def check_binding(spec, root):
    path = (root / spec["path"]).resolve()
    assert path.is_relative_to(root.resolve())
    assert binding(path)["bytes"] == spec["bytes"]
    assert binding(path)["sha256"] == spec["sha256"]
    return path


def field(value, pointer):
    for key in pointer.split("/")[1:]:
        key = key.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def run():
    report = read(OUT / "report.json")
    all_paths = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file()}
    assert {b["path"] for b in report["artifacts"]} == all_paths - {"report.json"}
    for spec in report["artifacts"]:
        check_binding(spec, OUT)
    code_freeze = read(ROOT / "research/application-rag-lab-code-freeze-v1.json")
    for spec in code_freeze["files"]:
        path = check_binding(spec, ROOT)
        assert (OUT / "code" / path.name).read_bytes() == path.read_bytes()
    tests = read(ROOT / "research/application-rag-lab-tests-v1.json")
    assert tests["tests_run"] == 7 and tests["successful"]
    for spec in tests["files"]:
        check_binding(spec, ROOT)
    freeze = read(ROOT / "research/application-rag-fixtures-freeze-v1.json")
    for spec in freeze["files"]:
        path = check_binding(spec, ROOT)
        if path.name != "expectations.json":
            assert (OUT / "inputs" / path.name).read_bytes() == path.read_bytes()
    assert not (OUT / "inputs/expectations.json").exists()
    assert report["analysis_expectations_loaded"] is False
    assert sha(canonical(report["contract"])) == report["contract_id"]
    packets = {p.stem: read(p) for p in (OUT / "packets").glob("*.json")}
    requests = {r["request_id"]: r for r in read(LAB / "requests.json")}
    assert packets.keys() == requests.keys()
    template = read(LAB / "template.json")
    encoding_objects = 0
    for rid, packet in packets.items():
        assert packet["request"] == requests[rid]
        assert packet["contract_id"] == report["contract_id"]
        assert sha(canonical({k: v for k, v in packet.items() if k != "packet_id"})) == packet["packet_id"]
        if packet["status"] != "ready":
            assert packet["encoding"] is None and not packet["registry"]
        selected = []
        encodings = []
        if packet["base_encoding"]:
            encodings.append((packet["base_encoding"], []))
        for trial in packet["packing_trials"]:
            assert trial["previous_ids"] == [r["id"] for r in selected]
            row = next(r for r in packet["candidates"] if r["id"] == trial["candidate_id"])
            encodings.append((trial["encoding"], selected + [row]))
            fits = trial["encoding"]["input_tokens"] <= requests[rid]["input_token_limit"]
            assert trial["decision"] == ("include" if fits else "exclude_over_budget")
            if fits:
                selected.append(row)
        assert selected == packet["registry"]
        if packet["encoding"]:
            encodings.append((packet["encoding"], selected))
            assert (OUT / "prompts" / f"{rid}.txt").read_bytes() == packet["encoding"]["rendered"].encode("utf-8")
        for encoding, rows in encodings:
            encoding_objects += 1
            user = json.dumps({"question": requests[rid]["query"], "evidence": [
                {k: row[k] for k in template["evidence_fields"]} for row in rows]},
                ensure_ascii=False, indent=2)
            assert encoding["messages"] == [
                {"role": "system", "content": template["system"]}, {"role": "user", "content": user}]
            assert encoding["input_tokens"] == len(encoding["input_ids"])
            assert encoding["attention_mask"] == [1] * encoding["input_tokens"]
            assert encoding["rendered_sha256"] == sha(encoding["rendered"].encode("utf-8"))
            assert encoding["direct_template_ids_equal"] is True
    assert encoding_objects == report["counts"]["encoding_calls"] == 63
    fixtures = {f["fixture_id"]: f for f in
                (json.loads(line) for line in (LAB / "responses.jsonl").read_text(encoding="utf-8").splitlines())}
    expected = {e["fixture_id"]: e for e in read(LAB / "expectations.json")}
    checks = {p.stem: read(p) for p in (OUT / "checks").glob("*.json")}
    assert fixtures.keys() == expected.keys() == checks.keys()
    citations, located_parts = 0, Counter()
    for fid, checked in checks.items():
        fixture = fixtures[fid]
        packet = packets[fixture["request_id"]]
        raw = (OUT / "raw-responses" / f"{fid}.utf8").read_bytes()
        assert raw == fixture["raw_response"].encode("utf-8")
        assert sha(raw) == checked["raw_sha256"] and len(raw) == checked["raw_bytes"]
        assert checked["packet_id"] == packet["packet_id"]
        assert checked["status"] == expected[fid]["expected_mechanical_status"]
        assert checked["deliverable"] is False and checked["semantic_support"] == "not_reviewed"
        for citation in checked["citations"]:
            citations += 1
            row = next(r for r in packet["registry"] if r["id"] == citation["evidence_id"])
            a, b = citation["codepoints"]
            u, v = citation["utf8_text_bytes"]
            assert row["text"][a:b] == citation["quote"]
            assert row["text"].encode("utf-8")[u:v].decode("utf-8") == citation["quote"]
            assert "".join(p["text"] for p in citation["parts"]) == citation["quote"]
            for part in citation["parts"]:
                located_parts[part["kind"]] += 1
                if part["kind"] == "synthetic_separator":
                    assert part["raw_coordinates"] is None
                    continue
                path = check_binding(part["file"], ROOT)
                assert (OUT / "source-snapshots" / part["file"]["path"]).read_bytes() == path.read_bytes() \
                    if part["kind"] == "raw_file" or path.name != "authored-corpus.json" else \
                    (OUT / "inputs" / path.name).read_bytes() == path.read_bytes()
                if part["kind"] == "raw_file":
                    a, b = part["raw_bytes"]
                    assert path.read_bytes()[a:b].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n") == part["text"]
                else:
                    text = field(read(path), part["json_pointer"])
                    a, b = part["codepoints"]
                    u, v = part["utf8_text_bytes"]
                    assert text[a:b] == part["text"]
                    assert text.encode("utf-8")[u:v].decode("utf-8") == part["text"]
        if checked["status"] == "needs_support_review":
            for span in checked["claim_spans"]:
                a, b = span["codepoints"]
                u, v = span["utf8_text_bytes"]
                text = checked["parsed"]["claims"][span["claim_index"]]["text"]
                assert checked["rendered_plaintext"][a:b] == text
                assert checked["rendered_plaintext"].encode("utf-8")[u:v].decode("utf-8") == text
    faults = read(OUT / "invalid-checks.json")
    assert len(faults) == 16 and all(x["matches_expected"] and x["state_unchanged"] for x in faults)
    assert Counter(c["status"] for c in checks.values()) == report["counts"]["response_statuses"]
    assert Counter(p["status"] for p in packets.values()) == report["counts"]["packet_statuses"]
    result = {"validated_utc": datetime.now(timezone.utc).isoformat(), "status": "passed",
              "scope": "saved-artifact integrity, identities, serialization, ranges, original bytes and frozen expectations; no re-encoding/generation",
              "report": binding(OUT / "report.json"), "validator": binding(Path(__file__)),
              "artifacts": len(report["artifacts"]), "artifact_bytes": sum(b["bytes"] for b in report["artifacts"]),
              "packets": len(packets), "saved_encodings": encoding_objects, "authored_responses": len(checks),
              "located_citations": citations, "located_part_kinds": dict(located_parts), "invalid_cases": len(faults),
              "semantic_review": "not performed by validator",
              "boundary_examples": {rid: {"status": packets[rid]["status"],
                  "included": [r["id"] for r in packets[rid]["registry"]],
                  "tokens": packets[rid]["encoding"]["input_tokens"] if packets[rid]["encoding"] else None}
                  for rid in ("R01", "R14", "R19", "R20", "R21", "R22")}}
    output = ROOT / "research/application-rag-lab-validation-v1.json"
    with output.open("xb") as stream:
        stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run()
