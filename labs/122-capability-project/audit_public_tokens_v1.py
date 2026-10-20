"""Independent literal-template/label reconstruction using the raw tokenizer backend."""
from pathlib import Path
import argparse
import hashlib
import json
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(Path(path).read_bytes())


def check(ok, message):
    if not ok:
        raise ValueError(message)


def audit(tokenizer_directory, prepared):
    prepared, tokenizer_directory = Path(prepared), Path(tokenizer_directory)
    original = HERE / "results/data-stage-v1/prepared"
    check(sha((original/"manifest.json").read_bytes()) == "d6590eafbeb5a11cd8033ec93cd7d3c6b3e60d897e7043ebff11260261e24163", "original data identity")
    lock = load(HERE/"public-source-lock-v1.json")
    for entry in lock["tokenizer_files"]:
        raw = (tokenizer_directory/entry["filename"]).read_bytes()
        check(len(raw) == entry["bytes"] and sha(raw) == entry["sha256"], "fixed tokenizer asset")
    manifest = load(prepared/"manifest.json")
    check({p.name for p in prepared.iterdir()} == {r["path"] for r in manifest["files"]} | {"manifest.json"}, "prepared inventory")
    for entry in manifest["files"]:
        check(Path(entry["path"]).name == entry["path"], "simple member path")
        raw = (prepared/entry["path"]).read_bytes()
        check(len(raw) == entry["bytes"] and sha(raw) == entry["sha256"], "prepared file identity")
    for name, digest in manifest["sources"].items():
        check(Path(name).name == name and sha((HERE/name).read_bytes()) == digest, "producer source identity")
    backend = Tokenizer.from_file(str(tokenizer_directory/"tokenizer.json"))
    system = (original/"system.txt").read_text(encoding="utf-8").removesuffix("\n")
    report = load(prepared/"report.json")
    summaries, total = {}, 0
    for family in ["new", "old"]:
        for split in ["train", "validation", "confirmation"]:
            name = f"{family}-{split}.jsonl"
            truth = [json.loads(b) for b in (original/name).read_bytes().splitlines()]
            rows = [json.loads(b) for b in (prepared/name).read_bytes().splitlines()]
            check(len(rows) == len(truth), "row count")
            inputs, prompts, counts = [], [], []
            for before, after in zip(truth, rows):
                check(all(after[k] == value for k, value in before.items()), "original row fields")
                prefix_text = ("<|im_start|>system\n"+system+"<|im_end|>\n<|im_start|>user\n"+
                               before["user"]+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")
                complete_text = prefix_text + before["answer"] + "<|im_end|>"
                prefix = backend.encode(prefix_text, add_special_tokens=False).ids
                complete = backend.encode(complete_text, add_special_tokens=False).ids
                check(complete[:len(prefix)] == prefix and complete[-1] == 151645, "independent prefix/end")
                expected_labels = [-100]*len(prefix) + complete[len(prefix):]
                check(all(type(x) is int for x in after["input_ids"]+after["labels"]+after["prompt_ids"]), "strict token types")
                check(after["prompt_ids"] == prefix and after["input_ids"] == complete[:-1], "independent input IDs")
                check(after["labels"] == expected_labels[1:], "one-shift answer labels")
                check(after["content_targets"] == len(complete)-len(prefix)-1 and after["eos_targets"] == 1,
                      "content/end counts")
                check(after["target_tokens"] == len(complete)-len(prefix), "target total")
                check(after["template_trailing_newline_excluded"] is True, "trailing newline contract")
                inputs.append(len(complete)-1); prompts.append(len(prefix)); counts.append(len(complete)-len(prefix))
            summaries[name] = {"rows": len(rows), "content_targets": sum(counts)-len(rows),
                               "eos_targets": len(rows), "total_targets": sum(counts),
                               "max_input_tokens": max(inputs), "max_prompt_tokens": max(prompts)}
            check(summaries[name] == report["statistics"][name], "aggregate counts")
            check(max(inputs) <= 1024, "length limit")
            total += len(rows)
    check(total == 1680, "total original examples")
    return {"passed": True, "rows": total, "statistics": summaries,
            "tokenized_manifest_sha256": sha((prepared/"manifest.json").read_bytes()),
            "scope": "literal one-turn non-thinking chat reconstructed independently of HF template application and producer labels; same tokenizer backend",
            "public_protocol_imported": False, "pretrained_model_executed": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    check(not output.exists(), "audit output already exists")
    result = audit(args.tokenizer, args.prepared)
    with output.open("xb") as f:
        f.write((json.dumps(result, ensure_ascii=False, indent=2)+"\n").encode())
    print(json.dumps(result, ensure_ascii=False, indent=2))
