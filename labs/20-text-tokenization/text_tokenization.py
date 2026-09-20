"""Deterministic educational byte BPE; no downloaded model or neural training."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform
import unicodedata

HERE = Path(__file__).resolve().parent
EOS_ID = 256
FIRST_MERGE_ID = 257
FORMAT = "llm-from-zero-byte-bpe-v1"


def text_bytes(text):
    if not isinstance(text, str):
        raise TypeError("text must be str")
    # Reject lone surrogates; they are not valid Unicode scalar values.
    return text.encode("utf-8", errors="strict")


def count_pairs(sequences):
    counts = Counter()
    for ids in sequences:
        counts.update(zip(ids, ids[1:]))
    return counts


def merge_pair(ids, pair, new_id):
    """Replace non-overlapping occurrences from left to right."""
    result = []
    index = 0
    while index < len(ids):
        if index + 1 < len(ids) and (ids[index], ids[index + 1]) == pair:
            result.append(new_id)
            index += 2
        else:
            result.append(ids[index])
            index += 1
    return result


class ByteBPE:
    def __init__(self, merges=()):
        self.merges = []
        self.vocab = {i: bytes([i]) for i in range(256)}
        seen = set()
        for index, pair in enumerate(merges):
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError("each merge must contain two previous IDs")
            pair = tuple(pair)
            if any(type(i) is not int or i not in self.vocab for i in pair):
                raise ValueError("merge may reference only earlier non-special IDs")
            if pair in seen:
                raise ValueError("duplicate merge rule")
            seen.add(pair)
            new_id = FIRST_MERGE_ID + index
            self.vocab[new_id] = self.vocab[pair[0]] + self.vocab[pair[1]]
            self.merges.append(pair)

    def encode(self, text, add_eos=False):
        if type(add_eos) is not bool:
            raise TypeError("add_eos must be bool")
        ids = list(text_bytes(text))
        for index, pair in enumerate(self.merges):
            ids = merge_pair(ids, pair, FIRST_MERGE_ID + index)
        if add_eos:
            ids.append(EOS_ID)
        return ids

    def decode_bytes(self, ids, strip_final_eos=False):
        if type(strip_final_eos) is not bool:
            raise TypeError("strip_final_eos must be bool")
        ids = list(ids)
        if any(type(i) is not int for i in ids):
            raise ValueError("IDs must be integers, not bool or float")
        if strip_final_eos and ids and ids[-1] == EOS_ID:
            ids = ids[:-1]
        if any(i not in self.vocab for i in ids):
            raise ValueError("unknown ID or unexpected special token")
        return b"".join(self.vocab[i] for i in ids)

    def decode(self, ids, strip_final_eos=False):
        return self.decode_bytes(ids, strip_final_eos).decode("utf-8", errors="strict")

    def to_dict(self):
        return {"format": FORMAT, "normalization": "none", "base": "all-256-bytes",
                "eos_id": EOS_ID, "merges": [list(pair) for pair in self.merges]}

    @classmethod
    def from_dict(cls, value):
        if not isinstance(value, dict) or set(value) != {
            "format", "normalization", "base", "eos_id", "merges"
        }:
            raise ValueError("invalid tokenizer fields")
        if (value["format"] != FORMAT or value["normalization"] != "none"
                or value["base"] != "all-256-bytes" or type(value["eos_id"]) is not int
                or value["eos_id"] != EOS_ID or not isinstance(value["merges"], list)):
            raise ValueError("unsupported tokenizer contract")
        return cls(value["merges"])


def train(texts, num_merges=2):
    if type(num_merges) is not int or num_merges < 0:
        raise ValueError("num_merges must be a nonnegative integer")
    if not isinstance(texts, (list, tuple)) or not texts:
        raise ValueError("supply a nonempty list of training strings")
    sequences = [list(text_bytes(text)) for text in texts]
    merges, history = [], []
    for index in range(num_merges):
        counts = count_pairs(sequences)
        if not counts:
            break
        # Highest frequency first; ties compare left ID then right ID.
        pair = min(counts, key=lambda item: (-counts[item], item))
        new_id = FIRST_MERGE_ID + index
        before = sequences
        sequences = [merge_pair(ids, pair, new_id) for ids in before]
        history.append({
            "step": index + 1, "pair": list(pair), "new_id": new_id,
            "pair_frequency": counts[pair],
            "all_pair_counts": [{"pair": list(p), "count": counts[p]} for p in sorted(counts)],
            "before": before, "after": sequences,
            "replacements": sum(map(len, before)) - sum(map(len, sequences)),
        })
        merges.append(pair)
    return ByteBPE(merges), history


def validate_records(records):
    if not isinstance(records, list) or not records:
        raise ValueError("corpus must be a nonempty list")
    seen = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != {"id", "split", "text"}:
            raise ValueError("each record needs exactly id, split, text")
        if not isinstance(record["id"], str) or not record["id"] or record["id"] in seen:
            raise ValueError("record IDs must be nonempty and unique")
        seen.add(record["id"])
        if not isinstance(record["split"], str) or record["split"] not in {"train", "validation", "test"}:
            raise ValueError("unknown split")
        text_bytes(record["text"])
    if not any(record["split"] == "train" for record in records):
        raise ValueError("at least one train record is required")


def train_records(records, num_merges=2):
    validate_records(records)
    training = [record["text"] for record in records if record["split"] == "train"]
    return train(training, num_merges)


def unicode_examples():
    # These are fixed, manually checked UAX #29 examples, not a segmentation algorithm.
    cases = [
        ("mixed", "我学AI🙂", ["我", "学", "A", "I", "🙂"]),
        ("precomposed", "\u00e9", ["\u00e9"]),
        ("combining", "e\u0301", ["e\u0301"]),
        ("zwj_emoji", "\U0001f469\u200d\U0001f4bb", ["\U0001f469\u200d\U0001f4bb"]),
        ("flag", "\U0001f1e8\U0001f1f3", ["\U0001f1e8\U0001f1f3"]),
        ("crlf", "\r\n", ["\r\n"]),
        ("empty", "", []),
    ]
    return [{
        "name": name, "text": text, "codepoints": [f"U+{ord(c):04X}" for c in text],
        "codepoint_count": len(text), "utf8_hex": text_bytes(text).hex(" "),
        "byte_count": len(text_bytes(text)), "manual_grapheme_segments": segments,
        "manual_grapheme_count": len(segments),
        "grapheme_basis": "fixed examples checked against UAX29 revision 41; not computed segmentation",
    } for name, text, segments in cases]


def make_report(records, num_merges=2):
    model, history = train_records(records, num_merges)
    encoded = []
    for record in records:
        ids = model.encode(record["text"])
        encoded.append({
            **record, "ids": ids, "ids_with_eos": model.encode(record["text"], add_eos=True),
            "token_count_without_eos": len(ids), "byte_count": len(text_bytes(record["text"])),
            "token_bytes_hex": [model.vocab[i].hex(" ") for i in ids],
            "decoded": model.decode(ids),
        })
    canonical = json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    training = [r for r in records if r["split"] == "train"]
    train_canonical = json.dumps(training, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    report = {
        "kind": "original_constructed_text_and_byte_bpe_not_a_released_model_tokenizer",
        "metadata": {"python": platform.python_version(), "ucd": unicodedata.unidata_version,
                     "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                     "corpus_canonical_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                     "training_records_canonical_sha256": hashlib.sha256(train_canonical.encode("utf-8")).hexdigest()},
        "config": {"num_merges_requested": num_merges, "normalization": "none",
                   "tie_break": "highest count, then smallest (left_id, right_id)",
                   "overlap": "count adjacent occurrences; replace left to right without overlap",
                   "document_boundary": "never join documents",
                   "training_ids": [r["id"] for r in training], "eos_id": EOS_ID},
        "tokenizer": model.to_dict(), "vocabulary_size_including_eos": len(model.vocab) + 1,
        "history": history, "records": encoded, "unicode_examples": unicode_examples(),
        "normalization_examples": [
            {"raw": value, **{form: unicodedata.normalize(form, value)
                             for form in ["NFC", "NFD", "NFKC", "NFKD"]}}
            for value in ["e\u0301", "\u00e9", "ＡＩ", "x²", "①", "A\nB"]
        ],
    }
    return model, report


def save_output(directory, model, report):
    directory.mkdir(parents=True, exist_ok=False)
    for name, value in [("tokenizer.json", model.to_dict()), ("report.json", report)]:
        with (directory / name).open("x", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--merges", type=int, default=2)
    parser.add_argument("--output", type=Path, help="new directory; default writes no files")
    args = parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error("output exists; choose a new directory")
    records = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))
    model, report = make_report(records, args.merges)
    if args.output is not None:
        save_output(args.output, model, report)
    print(json.dumps({"merges": report["tokenizer"]["merges"],
                      "vocabulary_size": report["vocabulary_size_including_eos"],
                      "records": [{"id": r["id"], "split": r["split"], "ids": r["ids"],
                                   "roundtrip": r["decoded"] == r["text"]} for r in report["records"]]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
