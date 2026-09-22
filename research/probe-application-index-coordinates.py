"""Generate original chapter examples and verify their source-span contract."""
import copy
import hashlib
import json
from pathlib import Path
import platform

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "research/reading/application-index-examples"
SCHEMA = ROOT / "research/reading/application-index-location-v1.schema.json"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def normalize(raw):
    """utf8-lf-v1: strict, no BOM/NUL; only CRLF and CR become LF."""
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError("bom_not_in_v1_contract")
    text = raw.decode("utf-8", errors="strict")
    if "\0" in text:
        raise ValueError("nul_not_in_v1_contract")
    chars, byte_boundaries = [], [0]
    position = byte_position = 0
    while position < len(text):
        char = text[position]
        if char == "\r":
            consumed = 2 if text[position:position + 2] == "\r\n" else 1
            position += consumed
            byte_position += consumed  # CR and LF are both one UTF-8 byte
            chars.append("\n")
        else:
            position += 1
            byte_position += len(char.encode("utf-8"))
            chars.append(char)
        byte_boundaries.append(byte_position)
    return "".join(chars), byte_boundaries


def locate(raw, source, needle):
    text, boundaries = normalize(raw)
    assert text.count(needle) == 1  # Only for generating this unambiguous authored example.
    start = text.index(needle)
    end = start + len(needle)
    return {
        "schema_version": "source-span-v1", "source": source,
        "raw_sha256": sha(raw), "normalized_sha256": sha(text.encode("utf-8")),
        "normalization": "utf8-lf-v1", "start_codepoint": start, "end_codepoint": end,
        "start_byte": boundaries[start], "end_byte": boundaries[end], "text": needle,
    }


def verify(span, raw, source, validator):
    if not validator.is_valid(span):
        return "schema_rejected"
    text, boundaries = normalize(raw)
    if span["source"] != source:
        return "source_identity_mismatch"
    if span["raw_sha256"] != sha(raw) or span["normalized_sha256"] != sha(text.encode("utf-8")):
        return "snapshot_hash_mismatch"
    # JSON Schema integer values may have a .0 encoding; normalize indexes after validation.
    start, end = int(span["start_codepoint"]), int(span["end_codepoint"])
    raw_start, raw_end = int(span["start_byte"]), int(span["end_byte"])
    if not 0 <= start < end <= len(text):
        return "codepoint_range_rejected"
    if (raw_start, raw_end) != (boundaries[start], boundaries[end]):
        return "byte_mapping_mismatch"
    if text[start:end] != span["text"]:
        return "text_slice_mismatch"
    original_piece = raw[raw_start:raw_end].decode("utf-8")
    if original_piece.replace("\r\n", "\n").replace("\r", "\n") != span["text"]:
        return "raw_slice_mismatch"
    return "matched"


def write_new(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)


def main():
    EXAMPLES.mkdir()
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    text_v1 = "# C01：一次参数更新\r\n\r\n损失：L(w)=(w-3)²。\r\n初值：5。\r\n学习率：0.25。\r\n批大小：未记录。\r\n"
    text_v2 = text_v1.replace("0.25", "0.1")
    sources, snapshots = [], {}
    for revision, raw in [("card-v1", text_v1.encode("utf-8")), ("card-v2", text_v2.encode("utf-8"))]:
        name = f"C01-{revision}.md"
        write_new(EXAMPLES / name, raw)
        source = {"collection_id": "course-index-demo", "doc_id": "C01", "source_revision": revision}
        normalized, boundaries = normalize(raw)
        snapshots[revision] = (raw, source)
        sources.append({"source": source, "file": (EXAMPLES / name).relative_to(ROOT).as_posix(),
                        "raw_sha256": sha(raw), "raw_bytes": len(raw),
                        "normalized_sha256": sha(normalized.encode("utf-8")),
                        "normalized_codepoints": len(normalized), "normalized_text": normalized,
                        "normalized_to_raw_byte_boundaries": boundaries})
    raw, source = snapshots["card-v1"]
    location = locate(raw, source, "学习率：0.25。\n")
    heading = locate(raw, source, "# C01：一次参数更新\n")
    example = {"origin": "authored_material_actual_coordinate_calculation",
               "sources": sources, "learning_rate_span": location, "heading_span": heading,
               "search_text_example": heading["text"] + "\n" + location["text"],
               "search_text_has_single_contiguous_source_span": False}
    checks = []

    def check(label, candidate, expected, chosen_raw=raw, chosen_source=source):
        actual = verify(candidate, chosen_raw, chosen_source, validator)
        checks.append({"label": label, "expected": expected, "actual": actual, "passed": actual == expected})

    check("complete correct span", location, "matched")
    check("heading span", heading, "matched")
    check("end before start", {**location, "end_codepoint": location["start_codepoint"] - 1}, "codepoint_range_rejected")
    check("empty codepoint range", {**location, "end_codepoint": location["start_codepoint"]}, "codepoint_range_rejected")
    check("out of range", {**location, "end_codepoint": 9999}, "codepoint_range_rejected")
    check("byte start inside prior codepoint", {**location, "start_byte": location["start_byte"] - 1}, "byte_mapping_mismatch")
    check("forgot CR in CRLF", {**location, "end_byte": location["end_byte"] - 1}, "byte_mapping_mismatch")
    check("invented text", {**location, "text": "学习率：8。\n"}, "text_slice_mismatch")
    check("wrong revision", {**location, "source": {**source, "source_revision": "card-v2"}}, "source_identity_mismatch")
    check("wrong raw hash", {**location, "raw_sha256": "0" * 64}, "snapshot_hash_mismatch")
    check("wrong normalized hash", {**location, "normalized_sha256": "0" * 64}, "snapshot_hash_mismatch")
    check("old span against v2", location, "source_identity_mismatch", *snapshots["card-v2"])
    check("float-encoded integer values", {**location, "start_codepoint": float(location["start_codepoint"])}, "matched")
    check("bool coordinate", {**location, "start_codepoint": True}, "schema_rejected")
    check("negative coordinate", {**location, "start_byte": -1}, "schema_rejected")
    check("extra field", {**location, "path": "other.md"}, "schema_rejected")
    check("hash trailing newline", {**location, "raw_sha256": location["raw_sha256"] + "\n"}, "schema_rejected")
    invalid = []
    for label, bad in [("BOM", b"\xef\xbb\xbfA"), ("NUL", b"A\0B"), ("bad UTF8", bytes.fromhex("eda080"))]:
        try:
            normalize(bad)
            invalid.append({"label": label, "rejected": False})
        except (ValueError, UnicodeError) as exc:
            invalid.append({"label": label, "rejected": True, "error": str(exc)})
    demonstration = "中A🙂e\u0301\r\n尾"
    normalized, boundaries = normalize(demonstration.encode("utf-8"))
    example["coordinate_demo"] = {
        "raw_text": demonstration, "normalized_text": normalized,
        "raw_utf8_hex": demonstration.encode("utf-8").hex(),
        "raw_bytes": len(demonstration.encode("utf-8")), "raw_codepoints": len(demonstration),
        "normalized_codepoints": len(normalized), "boundaries": boundaries,
        "characters": [{"index": i, "character": char, "codepoint": f"U+{ord(char):04X}",
                        "raw_start_byte": boundaries[i], "raw_end_byte": boundaries[i + 1]}
                       for i, char in enumerate(normalized)],
    }
    write_new(EXAMPLES / "coordinates.json", (json.dumps(example, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    result = {"all_passed": all(item["passed"] for item in checks) and all(item["rejected"] for item in invalid),
              "scope": "Source-span schema and original coordinate examples only; no chunking/index lifecycle or model execution.",
              "python": platform.python_version(), "checks": checks, "invalid_normalization_inputs": invalid,
              "files": [{"path": p.relative_to(ROOT).as_posix(), "bytes": len(p.read_bytes()), "sha256": sha(p.read_bytes())}
                        for p in [SCHEMA, *sorted(EXAMPLES.iterdir())]]}
    write_new(ROOT / "research/application-index-coordinate-check-v1.json",
              (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({"all_passed": result["all_passed"], "span_checks": len(checks),
                      "invalid_inputs_rejected": len(invalid), "location": location,
                      "coordinate_demo": example["coordinate_demo"]}, ensure_ascii=False, indent=2))
    if not result["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
