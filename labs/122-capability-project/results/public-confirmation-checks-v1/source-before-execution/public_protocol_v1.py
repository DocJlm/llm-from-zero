"""Fixed Qwen tokenizer, answer boundaries, and raw-byte reconstruction."""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
from task_v1 import SYSTEM, load_json, require, score_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def runtime_versions():
    versions = {name: importlib.metadata.version(name) for name in ["transformers", "tokenizers", "torch"]}
    require(versions["transformers"] == "4.57.3" and versions["tokenizers"] == "0.22.1"
            and versions["torch"].split("+")[0] == "2.9.1", "public runtime version differs from frozen contract")
    return versions


def verify_assets(directory, weights=False):
    directory = Path(directory).resolve()
    require(directory.is_dir(), "local model/tokenizer directory missing")
    lock = load_json((HERE / "public-source-lock-v1.json").read_bytes())
    verified = {}
    for item in lock["tokenizer_files"]:
        path = directory / item["filename"]
        require(path.is_file() and not path.is_symlink(), "missing or symlink tokenizer asset")
        raw = path.read_bytes()
        require(len(raw) == item["bytes"] and sha(raw) == item["sha256"], "tokenizer/config asset identity")
        verified[item["filename"]] = item["sha256"]
    if weights:
        item = lock["weight_artifact"]
        path = directory / item["rfilename"]
        require(path.is_file() and not path.is_symlink(), "fixed local weight file required; no automatic download")
        require(path.stat().st_size == item["size"], "weight byte size")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for part in iter(lambda: stream.read(8*1024*1024), b""):
                digest.update(part)
        require(digest.hexdigest() == item["lfs"]["sha256"], "weight SHA")
        verified[item["rfilename"]] = digest.hexdigest()
    return verified


def load_tokenizer(directory):
    runtime_versions()
    verify_assets(directory)
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(directory), local_files_only=True, trust_remote_code=False, use_fast=True)
    require(tokenizer.is_fast and tokenizer.pad_token_id == 151643 and tokenizer.eos_token_id == 151645, "tokenizer protocol IDs")
    require(tokenizer.vocab_size == 151643 and len(tokenizer) == 151669, "tokenizer vocabulary size")
    return tokenizer


def byte_inverse():
    visible = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256))
    chars = visible.copy()
    extra = 0
    for value in range(256):
        if value not in visible:
            visible.append(value)
            chars.append(256+extra)
            extra += 1
    return {chr(code): value for value, code in zip(visible, chars)}


class ByteVocabulary:
    def __init__(self, directory):
        verify_assets(directory)
        data = load_json((Path(directory)/"tokenizer.json").read_bytes())
        require(data["model"]["type"] == "BPE" and data["decoder"]["type"] == "ByteLevel", "fixed BPE/ByteLevel decoder required")
        inverse = byte_inverse()
        self.raw = {}
        for token, index in data["model"]["vocab"].items():
            require(type(index) is int and index not in self.raw, "normal vocabulary index")
            self.raw[index] = bytes(inverse[char] for char in token)
        require(set(self.raw) == set(range(151643)), "normal vocabulary contiguous identity")
        self.added = {row["id"]: row["content"] for row in data["added_tokens"]}
        require(set(self.added) == set(range(151643, 151669)), "added vocabulary identity")
        self.output_size = 151936

    def decode(self, ids):
        require(all(type(i) is int and 0 <= i < self.output_size for i in ids), "generated ID outside model vocabulary")
        invalid = [i for i in ids if i not in self.raw]
        return (None if invalid else b"".join(self.raw[i] for i in ids)), invalid

    def score(self, ids, stopped, problem):
        require(type(stopped) is bool, "explicit stop flag")
        if stopped:
            require(ids and ids[-1] == 151645 and 151645 not in ids[:-1], "terminal im_end")
        else:
            require(151645 not in ids, "missing EOS stop status")
        body = ids[:-1] if stopped else ids
        raw, invalid = self.decode(body)
        text, error = None, None
        if raw is not None:
            try:
                text = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                error = {"start": exc.start, "end": exc.end, "reason": exc.reason}
        if not stopped:
            score = {"outcome": "not_ended", "correct": False}
        elif invalid:
            score = {"outcome": "format_error", "correct": False, "reason": "added_or_unmapped_output_ID"}
        else:
            score = score_bytes(raw, True, problem)
        return {"answer_token_ids": body, "invalid_ids": invalid, "raw_hex": raw.hex() if raw is not None else None,
                "text": text, "decode_error": error, "score": score}


def encode_row(tokenizer, row, max_length=1024):
    require(type(row["user"]) is str and type(row["answer"]) is str and row["answer"], "nonempty message text")
    for value in [SYSTEM, row["user"], row["answer"]]:
        require(all(i < 151643 for i in tokenizer.encode(value, add_special_tokens=False)), "message contains protocol token")
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": row["user"]}]
    prefix = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, enable_thinking=False)
    complete = tokenizer.apply_chat_template(messages+[{"role": "assistant", "content": row["answer"]}],
        tokenize=True, add_generation_prompt=False, enable_thinking=False)
    require(complete[:len(prefix)] == prefix, "answer token boundary crosses generation prefix")
    require(complete[-2:] == [151645, 198], "completed template must end im_end plus one newline token")
    full = complete[:-1]
    require(len(full)-1 <= max_length and len(full) > len(prefix)+1, "empty/overlength answer, no truncation")
    answer = full[len(prefix):]
    require(answer[-1] == 151645 and all(i < 151643 for i in answer[:-1]), "answer protocol tokens")
    require(tokenizer.decode(answer[:-1], skip_special_tokens=False, clean_up_tokenization_spaces=False) == row["answer"],
            "answer token roundtrip")
    labels = [-100]*len(prefix) + answer
    return {**row, "prompt_ids": prefix, "input_ids": full[:-1], "labels": labels[1:],
            "content_targets": len(answer)-1, "eos_targets": 1, "target_tokens": len(answer),
            "template_trailing_newline_excluded": True}


def prepare(tokenizer_directory, source_directory, output):
    output = Path(output)
    require(not output.exists(), "public prepared output already exists")
    tokenizer = load_tokenizer(tokenizer_directory)
    source_directory = Path(source_directory)
    manifest_raw = (source_directory/"manifest.json").read_bytes()
    execution = load_json((HERE/"public-contract-v1.json").read_bytes())
    require(sha(manifest_raw) == execution["prepared_manifest_sha256"], "original data manifest")
    manifest = load_json(manifest_raw)
    for item in manifest["files"]:
        data = (source_directory/item["path"]).read_bytes()
        require(sha(data) == item["sha256"] and len(data) == item["bytes"], "source data member")
    payload, statistics, examples = {}, {}, {}
    vocab = ByteVocabulary(tokenizer_directory)
    for family in ["new", "old"]:
        for split in ["train", "validation", "confirmation"]:
            name = f"{family}-{split}.jsonl"
            raw_rows = [load_json(line) for line in (source_directory/name).read_bytes().splitlines()]
            rows = [encode_row(tokenizer, row) for row in raw_rows]
            for row in rows:
                answer_ids = [x for x in row["labels"] if x != -100]
                raw, invalid = vocab.decode(answer_ids[:-1])
                require(not invalid and raw.decode("utf-8") == row["answer"], "raw ByteLevel target reconstruction")
            payload[name] = b"".join((json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n").encode() for row in rows)
            statistics[name] = {"rows": len(rows), "content_targets": sum(r["content_targets"] for r in rows),
                                "eos_targets": len(rows), "total_targets": sum(r["target_tokens"] for r in rows),
                                "max_input_tokens": max(len(r["input_ids"]) for r in rows),
                                "max_prompt_tokens": max(len(r["prompt_ids"]) for r in rows)}
            examples[name] = {k: rows[0][k] for k in ["id", "user", "answer", "prompt_ids", "input_ids", "labels",
                                                       "content_targets", "eos_targets", "target_tokens"]}
    report = {"schema": "lab122-public-tokenized-v1", "runtime": runtime_versions(),
              "statistics": statistics, "vocabulary": {"base": 151643, "with_added": 151669,
                "model_output": 151936, "unmapped_output_ids": 267},
              "all_prefixes_match": True, "all_answer_byte_roundtrips": True,
              "pretrained_model_loaded": False, "model_weights_downloaded": False}
    payload["report.json"], payload["examples.json"] = json_bytes(report), json_bytes(examples)
    identity = {
        "schema": "lab122-public-tokenized-manifest-v1", "original_manifest_sha256": sha(manifest_raw),
        "tokenizer_assets": verify_assets(tokenizer_directory), "runtime": runtime_versions(),
        "sources": {name: sha((HERE/name).read_bytes()) for name in
                    ["public_protocol_v1.py", "public-contract-v1.json", "public-source-lock-v1.json", "task_v1.py"]},
        "files": [{"path": name, "bytes": len(data), "sha256": sha(data)} for name, data in sorted(payload.items())],
    }
    payload["manifest.json"] = json_bytes(identity)
    output.mkdir(parents=True)
    for name, data in payload.items():
        (output/name).write_bytes(data)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.tokenizer, args.source, args.output), ensure_ascii=False, indent=2))
