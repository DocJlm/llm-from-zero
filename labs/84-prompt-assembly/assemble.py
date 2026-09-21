"""Assemble three fixed teaching prompts offline; never call a model."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys


SOURCE_NAMES = ("template.json", "input.json", "reference.json")
VARIANTS = (("V0", ()), ("V1", ("D1",)), ("V2", ("D1", "D2")))
CHECKPOINT_IDS = (
    "gradient", "update", "batch_unknown", "needed_record", "overall_consistency"
)
REPO_PATH = "labs/84-prompt-assembly"


class ContractError(ValueError):
    """An input or output-location contract was not satisfied."""


def _object(value: object, keys: set[str], where: str) -> dict:
    if type(value) is not dict:
        raise ContractError(f"{where}: expected an object")
    if set(value) != keys:
        missing = sorted(keys - set(value))
        extra = sorted(set(value) - keys)
        raise ContractError(f"{where}: missing keys={missing}; extra keys={extra}")
    return value


def _text(value: object, where: str) -> str:
    if type(value) is not str or not value.strip():
        raise ContractError(f"{where}: expected a nonempty string")
    if "\r" in value or value.endswith("\n"):
        raise ContractError(f"{where}: use LF internally and no final newline")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ContractError(f"{where}: not valid UTF-8 text") from exc
    return value  # Validation does not strip or normalize the original text.


def _equal(value: object, expected: object, where: str) -> None:
    if type(value) is not type(expected) or value != expected:
        raise ContractError(f"{where}: expected {expected!r}")


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ContractError(f"non-JSON numeric constant: {value}")


def read_source(path: Path) -> tuple[bytes, dict]:
    raw = path.read_bytes()
    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_invalid_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ContractError) as exc:
        raise ContractError(f"{path.name}: {exc}") from exc
    return raw, parsed


def validate_sources(template: dict, data: dict, reference: dict) -> None:
    _object(template, {
        "schema_version", "template_id", "template_version", "system",
        "task_prefix", "headings", "separator",
    }, "template.json")
    for key, expected in {
        "schema_version": "prompt-template-v1",
        "template_id": "learning-assistant-prompts",
        "template_version": "template-v1",
        "task_prefix": "任务：",
        "separator": "\n\n",
    }.items():
        _equal(template[key], expected, f"template.json.{key}")
    _text(template["system"], "template.json.system")
    headings = _object(template["headings"], {
        "examples", "current_material", "current_question"
    }, "template.json.headings")
    for key, expected in {
        "examples": "## 演示",
        "current_material": "## 当前材料",
        "current_question": "## 当前问题",
    }.items():
        _equal(headings[key], expected, f"template.json.headings.{key}")

    _object(data, {
        "schema_version", "input_version", "data_origin", "split",
        "task", "current_material", "examples",
    }, "input.json")
    for key, expected in {
        "schema_version": "prompt-input-v1", "input_version": "input-v1",
        "data_origin": "authored", "split": "public_dev",
    }.items():
        _equal(data[key], expected, f"input.json.{key}")
    task = _object(data["task"], {"id", "version", "question"}, "input.json.task")
    _equal(task["id"], "PROMPT-C01", "input.json.task.id")
    _equal(task["version"], "task-v1", "input.json.task.version")
    _text(task["question"], "input.json.task.question")
    material = _object(data["current_material"], {
        "id", "version", "text"
    }, "input.json.current_material")
    _equal(material["id"], "C01", "input.json.current_material.id")
    _equal(material["version"], "card-v1", "input.json.current_material.version")
    _text(material["text"], "input.json.current_material.text")
    examples = data["examples"]
    if type(examples) is not list or len(examples) != 2:
        raise ContractError("input.json.examples: expected exactly D1 and D2")
    for i, expected_id in enumerate(("D1", "D2")):
        where = f"input.json.examples[{i}]"
        example = _object(examples[i], {"id", "version", "text"}, where)
        _equal(example["id"], expected_id, f"{where}.id")
        _equal(example["version"], "demo-v1", f"{where}.version")
        _text(example["text"], f"{where}.text")

    _object(reference, {
        "schema_version", "reference_version", "task_id", "task_version",
        "material_id", "material_version", "data_origin", "split", "checkpoints",
    }, "reference.json")
    for key, expected in {
        "schema_version": "prompt-reference-v1", "reference_version": "reference-v1",
        "task_id": task["id"], "task_version": task["version"],
        "material_id": material["id"], "material_version": material["version"],
        "data_origin": data["data_origin"], "split": data["split"],
    }.items():
        _equal(reference[key], expected, f"reference.json.{key}")
    checkpoints = reference["checkpoints"]
    if type(checkpoints) is not list or len(checkpoints) != len(CHECKPOINT_IDS):
        raise ContractError("reference.json.checkpoints: expected five checkpoints")
    for i, expected_id in enumerate(CHECKPOINT_IDS):
        where = f"reference.json.checkpoints[{i}]"
        point = _object(checkpoints[i], {"id", "text"}, where)
        _equal(point["id"], expected_id, f"{where}.id")
        _text(point["text"], f"{where}.text")


def build_messages(template: dict, data: dict, example_ids: tuple[str, ...]) -> list[dict]:
    """Use explicit input fields only. The reference object is not an argument."""
    if example_ids not in ((), ("D1",), ("D1", "D2")):
        raise ContractError("only the V0/V1/V2 example selections are supported")
    headings = template["headings"]
    separator = template["separator"]
    blocks = [template["task_prefix"] + data["task"]["id"]]
    if example_ids:
        by_id = {example["id"]: example for example in data["examples"]}
        selected = separator.join(by_id[item_id]["text"] for item_id in example_ids)
        blocks.append(headings["examples"] + "\n" + selected)
    blocks.append(headings["current_material"] + "\n" + data["current_material"]["text"])
    blocks.append(headings["current_question"] + "\n" + data["task"]["question"])
    return [
        {"role": "system", "content": template["system"]},
        {"role": "user", "content": separator.join(blocks)},
    ]


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def write_exclusive(path: Path, raw: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(raw)


def assemble_run(source_dir: Path, out_dir: Path) -> dict:
    """Internal source_dir supports offline tests; the CLI always uses this lab."""
    sources = {name: read_source(source_dir / name) for name in SOURCE_NAMES}
    template = sources["template.json"][1]
    data = sources["input.json"][1]
    reference = sources["reference.json"][1]
    validate_sources(template, data, reference)
    code_raw = Path(__file__).read_bytes()
    try:
        out_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise ContractError(f"output already exists; choose a new directory: {out_dir}") from exc
    (out_dir / "sources").mkdir()
    (out_dir / "reference").mkdir()
    source_records = []
    version_keys = {
        "template.json": "template_version", "input.json": "input_version",
        "reference.json": "reference_version",
    }
    for name, (raw, parsed) in sources.items():
        prefix = "reference" if name == "reference.json" else "sources"
        relative = f"{prefix}/{name}"
        write_exclusive(out_dir / relative, raw)
        source_records.append({
            "repository_path": f"{REPO_PATH}/{name}", "snapshot_file": relative,
            "version": parsed[version_keys[name]], "bytes": len(raw), "sha256": sha256(raw),
        })

    variants = []
    by_id = {example["id"]: example for example in data["examples"]}
    for variant_id, example_ids in VARIANTS:
        messages = build_messages(template, data, example_ids)
        raw = json_bytes(messages)
        filename = f"{variant_id}.messages.json"
        write_exclusive(out_dir / filename, raw)
        variants.append({
            "variant_id": variant_id, "example_ids": list(example_ids),
            "example_versions": [by_id[item_id]["version"] for item_id in example_ids],
            "example_count": len(example_ids),
            "template_id": template["template_id"], "template_version": template["template_version"],
            "task_id": data["task"]["id"], "task_version": data["task"]["version"],
            "material_id": data["current_material"]["id"],
            "material_version": data["current_material"]["version"],
            "messages_file": filename, "messages_sha256": sha256(raw),
            "messages_json_bytes": len(raw), "message_count": len(messages),
            "content_measurements": [
                {"index": i, "role": message["role"],
                 "unicode_codepoints": len(message["content"]),
                 "utf8_bytes": len(message["content"].encode("utf-8"))}
                for i, message in enumerate(messages)
            ],
        })

    report = {
        "schema_version": "prompt-assembly-report-v1", "status": "assembled",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "experiment_kind": "offline_prompt_assembly",
        "data_origin": data["data_origin"], "split": data["split"],
        "model_execution": "not_performed", "tokenizer_execution": "not_performed",
        "source_files": source_records,
        "code": {"repository_path": f"{REPO_PATH}/assemble.py",
                 "bytes": len(code_raw), "sha256": sha256(code_raw)},
        "variants": variants,
        "limits": [
            "The saved messages have not been rendered with a model chat template.",
            "Unicode codepoints and UTF-8 bytes are not token counts.",
            "No model output, answer quality, or improvement has been measured.",
            "A relative CLI --out path is interpreted from the invocation working directory.",
        ],
    }
    write_exclusive(out_dir / "report.json", json_bytes(report))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="离线保存固定 V0/V1/V2 消息；不调用模型。", allow_abbrev=False
    )
    parser.add_argument("--out", type=Path, required=True, help="必须尚不存在的输出目录")
    args = parser.parse_args(argv)
    try:
        assemble_run(Path(__file__).resolve().parent, args.out)
    except ContractError as exc:
        print(f"输入或输出约定不符：{exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"读写失败，已写文件予以保留：{exc}", file=sys.stderr)
        return 1
    print(f"已保存三份离线消息：{args.out / 'report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
