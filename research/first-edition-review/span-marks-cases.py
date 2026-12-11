"""Check all possible write orders with the frozen label writer and decoder."""
from collections import Counter
from importlib import import_module
from itertools import permutations
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE, ROOT, read, write, digest


OUTPUT = Path(__file__).with_suffix(".json")
READING = ROOT / "research/reading"
sys.path.insert(0,str(READING))
base = import_module("base-ner-spans-20261212")
TEXT = "去蓝桥书店吧"
SPANS = [("地名",1,3),("店名",1,5),("类别",3,5)]


def describe(span):
    name,start,end = span
    return f"{TEXT[start:end]}（{name}）"


def test_cases():
    inputs = {}
    original = read(base.RESULT)
    assert original["script"] == digest(Path(base.__file__))
    methods, _, _ = base.load(inputs)
    assert all(original["inputs"][k]==v for k,v in inputs.items())
    tagmap = {"O":0}
    for name,_,_ in SPANS:
        for code in "BMES":
            tagmap[code+"-"+name] = len(tagmap)
    reverse = {v:k for k,v in tagmap.items()}
    cases = []
    with TemporaryDirectory() as name:
        folder = Path(name)
        vocab = folder/"alphabet.json"
        write(vocab,["<PAD>","<UNK>",*TEXT])
        tok = methods["CharTokenizer"](methods["Vocabulary"](vocab))
        for count in (2,3):
            for seq in permutations(SPANS[:count]):
                records = []
                for k in range(1,count+1):
                    records.append(dict(text=TEXT,entities=[dict(type=t,entity=TEXT[i:j],start_idx=i,end_idx=j-1)
                                                           for t,i,j in seq[:k]]))
                path = folder/"toy.json"
                write(path,records)
                loaded = methods["NerDataset"](path,tok,tagmap)
                steps = []
                for k,p in enumerate(seq):
                    ids = loaded[k]["label_ids"]
                    tags = [reverse[v] for v in ids.tolist()]
                    assert tags[0] == tags[-1] == "O"
                    steps.append(dict(name=describe(p),marks=[v.replace("-","") for v in tags[1:5]],broken=[]))
                got = methods["_trans_entity2tuple"](ids,reverse)
                assert got == base.oracle(tags,{s[0] for s in SPANS})
                # Independently keep a mark only if no later interval intersects it.
                live = {item for i,item in enumerate(seq)
                        if all(item[2]<=x[1] or x[2]<=item[1] for x in seq[i+1:])}
                assert got == live and got
                steps[-1]["broken"] = [TEXT[i] for i in range(1,5) if not any(x[1]<=i<x[2] for x in got)]
                complete = sorted(got,key=lambda s:s[1])
                cases.append(dict(steps=steps,found="、".join(map(describe,complete)),
                                  missing="、".join(describe(p) for p in seq if p not in got),
                                  scores=["F1 = 1",f"F1 = {2*len(got)}/{len(got)+count}"]))
    totals = Counter(c["scores"][-1] for c in cases)
    assert totals=={"F1 = 2/3":2, "F1 = 2/4":4, "F1 = 4/5":2}
    return dict(script=digest(Path(__file__)), parent=digest(base.RESULT), cases=cases,
                data=original["counts"]["dev"]["counts"], counts=totals, weights_loaded=False)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    report=test_cases()
    if sys.argv[1:]==["--write"]:
        write(OUTPUT,report)
    else:
        assert not sys.argv[1:] and report==read(OUTPUT)
    print(report["counts"])
