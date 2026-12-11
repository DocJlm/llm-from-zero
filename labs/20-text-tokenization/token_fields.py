"""Inspect twelve fixed inputs and optionally replay two pinned Meta tokenizer implementations."""
import argparse
import codecs
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT/"research/reading/llama-token-fields-20261211.py"
SNAPSHOT = PROBE.with_suffix(".json")
MANIFEST = ROOT/"research/manifests/llama-token-fields-20261211.json"
CACHE = ROOT/".references/llama-token-fields-20261211"


def inspect_bytes(parts):
    """Keep incomplete UTF-8 at a token boundary until the next bytes arrive."""
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    pieces = []
    invalid = 0
    for item in parts:
        raw = bytes.fromhex(item)
        try:
            raw.decode("utf8")
        except UnicodeDecodeError:
            invalid += 1
        pieces.append(decoder.decode(raw, final=False))
    tail = decoder.decode(b"", final=True)
    assert not tail
    return pieces, invalid


def samples(record):
    assert record["inputs"] == sha256(MANIFEST.read_bytes()).hexdigest()
    n = record["base_entries"]
    common = record["common_spellings"]
    fixed = len(record["same_id_and_spelling"])
    assert n == 128000 and fixed + record["shared_but_moved"] == common == 251
    assert record["special_per_implementation"]-fixed == record["different_spelling_at_same_id"] == 249
    versions = list(record["versions"])
    assert versions == ["llama3","llama-models"]
    first, second = [record["versions"][k] for k in versions]
    assert first["examples"].keys() == second["examples"].keys()
    cases = []
    for text, a in first["examples"].items():
        b = second["examples"][text]
        assert a["ids"] == b["ids"] and a["bytes_hex"] == b["bytes_hex"]
        assert all(0 <= t < n for t in a["ids"])
        pieces, invalid = inspect_bytes(a["bytes_hex"])
        assert "".join(pieces) == text and len(pieces) == len(a["ids"])
        assert a["invalid_in_isolation"] == b["invalid_in_isolation"] == invalid
        rows = []
        for key, data in zip(versions, (a, b), strict=True):
            special = data["allowed"] != data["ids"]
            if special:
                assert len(data["allowed"]) == 1 and n <= data["allowed"][0] < n+256
            rows.append(dict(allowed=data["allowed"], special=special,
                             in_stop=any(i in record["versions"][key]["stops"] for i in data["allowed"])))
        cases.append(dict(text=text, literal=a["ids"], hex=a["bytes_hex"], pieces=pieces, versions=rows))
    assert len(cases) == 12
    return dict(implementations=versions, cases=cases)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", type=int, default=9, choices=range(1,13))
    phase = parser.add_mutually_exclusive_group()
    phase.add_argument("--fetch", action="store_true", help="Only download missing pinned files and check hashes")
    phase.add_argument("--replay", action="store_true", help="Use the cached files to run both tokenizer classes")
    parser.add_argument("--cache",type=Path,default=CACHE)
    args=parser.parse_args()
    original=json.loads(SNAPSHOT.read_bytes())
    view=samples(original)
    if args.fetch or args.replay:
        probe = run_path(str(PROBE))
        files=probe["inputs"](args.cache,args.fetch)
        print("Verified",len(files),"files,",sum(map(len,files.values())),"bytes")
        if args.replay:
            with TemporaryDirectory() as d:
                actual=probe["compare"](Path(d),files)
            assert actual == original, "Check the tiktoken version and input files."
            assert samples(actual)==view
            print("Both tokenizers matched: 128000 byte entries, 256 special IDs and 12 examples each.")
    print(json.dumps(view["cases"][args.sample-1], ensure_ascii=False, indent=2))


if __name__=="__main__":
    main()
