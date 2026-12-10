"""Capture small authored probes from both already verified, pinned tokenizer files."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import tokenizers
from tokenizers import Tokenizer

from part17_reader_zip import ROOT, HERE, read, write

CASES = [
    ("accent", "é"), ("combining", "e\u0301"), ("wide", "ＡＢＣ"), ("ascii", "ABC"),
    ("sentence", "Turn the page."), ("spaced", " Turn the page."), ("control", "\x01"),
    ("document", "<|endoftext|>"), ("eos", "<|eos|>"), ("empty", ""),
    ("chinese", "猫读书"), ("puzzle", "🧩")
]
DEST = ROOT/"labs/20-text-tokenization/roundtrip-reference.json"


def capture():
    previous = read(ROOT/"research/reading/bpe-artifacts-20261210.json")
    base = Path("coursework/assignment1-basics")
    sources, outputs = [], []
    for rel in ("bpe_tokenizer/tokenizer.json", "Assignment1_Ablations/tokenizer.json"):
        name = (base/rel).as_posix()
        file = ROOT/".references/datawhalechina/diy-llm"/name
        digest = sha256(file.read_bytes()).hexdigest()
        assert digest == previous["hashes"][rel]["sha256"]
        t = Tokenizer.from_file(str(file))
        rows = []
        for key, text in CASES:
            ids = t.encode(text).ids
            rows.append(dict(key=key, text=text, ids=ids, keep=t.decode(ids,skip_special_tokens=False),
                             skip=t.decode(ids,skip_special_tokens=True)))
        outputs.append(rows)
        sources.append(dict(path=name, sha256=digest, url="https://github.com/datawhalechina/diy-llm/blob/"
                            +previous["commit"]+"/"+name))
    assert outputs[0] == outputs[1]
    return dict(tokenizers=tokenizers.__version__,commit=previous["commit"],sources=sources,cases=outputs[0])


if __name__=="__main__":
    data=capture()
    if sys.argv[1:]==["--write"]:
        write(DEST,data)
    assert data==read(DEST)
    print(len(data["sources"]), len(data["cases"]),data["cases"][6])
