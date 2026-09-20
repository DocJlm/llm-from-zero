"""Optional offline GPT-2 tokenizer measurement; no weights or downloads.

Pass an existing original GPT-2 repository cache with src/encoder.py and
models/124M/{encoder.json,vocab.bpe}. These exact files are checked before import.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import platform
import sys

EXPECTED = {
    "src/encoder.py": "84caddd892377b74de8b61f1fdf2437de9dc025c2f3bc73a981edcb0605e4f9a",
    "models/124M/encoder.json": "196139668be63f3b5d6574427317ae82f612a97c5d1cdaf36ed2256dbf636783",
    "models/124M/vocab.bpe": "1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5",
}
DEMONSTRATIONS = [
    ("2+1等于几？", "3"),
    ("列表第一个位置编号是多少？", "0"),
    ("把重复代码放在哪一种结构里？", "函数"),
    ("True是什么类型？", "布尔"),
]


def prompt(k: int) -> str:
    if type(k) is not int or not 0 <= k <= len(DEMONSTRATIONS):
        raise ValueError("K must be an integer between 0 and 4")
    parts = ["请给中文学习助手的练习题一个简短答案。"]
    parts.extend(f"问：{question}\n答：{answer}" for question, answer in DEMONSTRATIONS[:k])
    parts.append("问：5+2等于几？\n答：")
    return "\n\n".join(parts)


def measure(root: Path) -> dict:
    for name, digest in EXPECTED.items():
        path = root / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Source SHA mismatch: {name}")
    spec = importlib.util.spec_from_file_location("official_gpt2_encoder_for_lab29", root / "src/encoder.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load the verified tokenizer module")
    module = importlib.util.module_from_spec(spec)
    old_bytecode_setting = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = old_bytecode_setting
    encoder = module.get_encoder("124M", str(root / "models"))
    texts = [(f"K={k}", prompt(k), k) for k in (0, 1, 2, 4)]
    texts += [(name, text, None) for name, text in [
        ("hello", "Hello"), ("space_hello", " Hello"), ("upper", "HELLO"),
        ("chinese", "你好，世界！"), ("literal_eot", "<|endoftext|>"),
    ]]
    cases = []
    for name, text, k in texts:
        ids = encoder.encode(text)
        decoded = encoder.decode(ids)
        if decoded != text:
            raise AssertionError(f"roundtrip failed: {name}")
        cases.append({"name": name, "K": k, "text": text, "codepoints": len(text),
                      "utf8_bytes": len(text.encode("utf-8")), "ids": ids,
                      "tokens": len(ids), "decoded": decoded})
    return {"scope": "Actual official GPT-2 tokenization of original examples; no language model output",
            "python": platform.python_version(), "regex": importlib.metadata.version("regex"),
            "commit": "9b63575ef42771a015060c964af2c3da4cf7c8ab", "source_sha256": EXPECTED,
            "vocabulary": len(encoder.encoder), "special_eot_id": encoder.encoder["<|endoftext|>"],
            "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoder-root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    text = json.dumps(measure(args.encoder_root), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output is None:
        print(text, end="")
    else:
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
