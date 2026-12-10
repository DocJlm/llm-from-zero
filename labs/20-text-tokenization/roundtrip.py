"""Compare Lab20's original byte-preserving codec with observations from two fixed BPE files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from text_tokenization import train_records

HERE = Path(__file__).resolve().parent


def compare(cases, model, upstream=None):
    rows = []
    for case in cases:
        text = case["text"]
        ids = model.encode(text)
        decoded = model.decode(ids)
        observed = {key:case[key] for key in ("ids","keep","skip")}
        if upstream is not None:
            fixed_ids = upstream.encode(text).ids
            actual = dict(ids=fixed_ids,keep=upstream.decode(fixed_ids,skip_special_tokens=False),
                          skip=upstream.decode(fixed_ids,skip_special_tokens=True))
            if actual != observed:
                raise ValueError(f"observed upstream output changed for {case['key']}")
        rows.append(dict(case=case["key"],text=text,codepoints=[f"U+{ord(ch):04X}" for ch in text],
                         utf8_hex=text.encode("utf8").hex(" "),lab_ids=ids,lab_decoded=decoded,
                         lab_exact=decoded==text,upstream=observed,upstream_exact=observed["keep"]==text))
    return rows


def main():
    reference=json.loads((HERE/"roundtrip-reference.json").read_bytes())
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[c["key"] for c in reference["cases"]], help="show one fixed input")
    parser.add_argument("--tokenizer", type=Path, help="optional local pinned Datawhale tokenizer.json")
    args=parser.parse_args()
    upstream=None
    if args.tokenizer:
        digest=sha256(args.tokenizer.read_bytes()).hexdigest()
        if digest not in {s["sha256"] for s in reference["sources"]}:
            parser.error("file does not match either source SHA-256 in roundtrip-reference.json")
        try:
            from tokenizers import Tokenizer
        except ImportError:
            parser.error("upstream replay needs the optional tokenizers package")
        upstream=Tokenizer.from_file(str(args.tokenizer))
    corpus=json.loads((HERE/"corpus.json").read_bytes())
    model,_=train_records(corpus)
    cases=[c for c in reference["cases"] if args.case in (None,c["key"])]
    report=dict(upstream_source="checked_local_file" if upstream else "recorded_reference",
                cases=compare(cases,model,upstream))
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
