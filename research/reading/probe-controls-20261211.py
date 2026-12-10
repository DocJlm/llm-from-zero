"""Apply the author's POS control-label generator to fixed EWT splits and score a training-only lookup."""
import ast
import argparse
from collections import Counter, defaultdict, namedtuple
from contextlib import redirect_stdout
from hashlib import sha256
import io
import itertools
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import torch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CACHE=ROOT/".references/hewitt-control-20261211"
Observation=namedtuple("Observation",("sentence","xpos_sentence"))


def checked(path, row):
    raw=path.read_bytes()
    assert len(raw)==row["bytes"] and sha256(raw).hexdigest()==row["sha256"],path
    return raw


def fetch_inputs():
    manifest=json.loads((ROOT/"research/manifests/probe-controls-20261211.json").read_bytes())
    author=next(row for row in manifest["author_repository"]["inputs"] if row["path"]=="control-tasks/task.py")
    wanted=[(CACHE/"files"/author["path"],author)]
    wanted.extend((CACHE/"data"/r["path"],r) for r in manifest["corpus"]["files"] if r["path"].endswith(".conllu"))
    for path,row in wanted:
        if path.is_file():
            checked(path,row)
            continue
        with urlopen(row["url"],timeout=90) as response:
            raw=response.read(row["bytes"]+1)
        if len(raw)!=row["bytes"] or sha256(raw).hexdigest()!=row["sha256"]:
            raise ValueError(f"Source mismatch: {row['path']}")
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as output:
            output.write(raw)


def corpus(raw):
    observations=[]
    tokens,tags=[],[]
    for line in raw.decode("utf8").splitlines()+[""]:
        if not line:
            if tokens:
                observations.append(Observation(tuple(tokens),tuple(tags)))
                tokens,tags=[],[]
            continue
        if line.startswith("#"):
            continue
        fields=line.split("\t")
        assert len(fields)==10
        if fields[0].isdigit():  # Syntactic words; omit range records and enhanced empty nodes.
            tokens.append(fields[1])
            tags.append(fields[4])
    assert all(len(o.sentence)==len(o.xpos_sentence) for o in observations)
    return observations


def control_class(manifest):
    row=next(p for p in manifest["author_repository"]["inputs"] if p["path"]=="control-tasks/task.py")
    code=ast.parse(checked(CACHE/"files"/row["path"], row))
    names={"Task","PartOfSpeechLabelTask","CorruptedPartOfSpeechLabelTask"}
    nodes=[n for n in code.body if (isinstance(n,ast.ClassDef) and n.name in names) or
           (isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="PTB_TRAIN_EMPIRICAL_POS_DISTRIBUTION")]
    assert len(nodes)==4
    space=dict(torch=torch,np=np,Counter=Counter,itertools=itertools)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"fixed-author-task","exec"),space)
    return space["CorruptedPartOfSpeechLabelTask"]


def most_common(counts):
    return min(counts,key=lambda label:(-counts[label],label))


def score(splits, label_sets):
    by_form=defaultdict(Counter)
    training=Counter()
    for o,labels in zip(splits[0],label_sets[0],strict=True):
        for form,label in zip(o.sentence,labels,strict=True):
            by_form[form][label]+=1
            training[label]+=1
    lookup={form:most_common(counts) for form,counts in by_form.items()}
    fallback=most_common(training)
    result={}
    for split,observations,labels_list in zip(("dev","test"),splits[1:],label_sets[1:],strict=True):
        groups={key:dict(correct=0,total=0) for key in ("seen","unseen")}
        for o,labels in zip(observations,labels_list,strict=True):
            for form,label in zip(o.sentence,labels,strict=True):
                row=groups["seen" if form in lookup else "unseen"]
                row["total"]+=1
                row["correct"]+=lookup.get(form,fallback)==label
        result[split]=dict(**groups,correct=sum(g["correct"] for g in groups.values()),total=sum(g["total"] for g in groups.values()))
    return dict(fallback=fallback,types_seen=len(lookup),result=result),by_form


def run():
    manifest=json.loads((ROOT/"research/manifests/probe-controls-20261211.json").read_bytes())
    corpus_files={r["path"]:r for r in manifest["corpus"]["files"]}
    splits=[corpus(checked(CACHE/"data"/n,corpus_files[n])) for n in (f"en_ewt-ud-{s}.conllu" for s in ("train","dev","test"))]
    stats={name:dict(sentences=len(obs),tokens=sum(len(o.sentence) for o in obs),types=len({w for o in obs for w in o.sentence}))
           for name,obs in zip(("train","dev","test"),splits,strict=True)}
    pos,counts=score(splits,[[o.xpos_sentence for o in split] for split in splits])
    control=control_class(manifest)
    runs=[]
    for seed in (17,29):
        task=control({"seed":seed,"probe":{"misc":{"corrupted_token_percent":1.0}}})
        with redirect_stdout(io.StringIO()):
            task.prepare(*splits)
        labels=[[[int(x) for x in task.labels(o).tolist()] for o in split] for split in splits]
        control_score,_=score(splits,labels)
        for obs,records in zip(splits,labels,strict=True):
            for o,ids in zip(obs,records,strict=True):
                assert ids==[task.rand_type_vocab[w] for w in o.sentence]
        for split,row in control_score["result"].items():
            assert row["seen"]["correct"]==row["seen"]["total"]==pos["result"][split]["seen"]["total"]
        mapping=json.dumps(sorted(task.rand_type_vocab.items()),ensure_ascii=False,separators=(",",":")).encode()
        runs.append(dict(seed=seed,mapping_sha256=sha256(mapping).hexdigest(),mapped_types=len(task.rand_type_vocab),**control_score))
    return dict(splits=stats,linguistic=pos,control=runs,examples={w:dict(counts[w].most_common()) for w in ("can","book","like")},
                torch=str(torch.__version__),numpy=np.__version__,
                scope="Case-sensitive word-form lookup on the fixed EWT syntactic words, including punctuation. No contextual representations or fitted neural probe; no PTB, ELMo or paper result reproduced.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true",help="Retrieve four missing inputs from the fixed sources.")
    parser.add_argument("--report",type=Path,help="New report path. The maintenance default updates the adjacent JSON.")
    args=parser.parse_args()
    if args.report and args.report.exists():
        parser.error("Choose a new report file.")
    if args.fetch:
        fetch_inputs()
    report=run()
    raw=(json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode()
    if args.report:
        with args.report.open("xb") as out:
            out.write(raw)
    else:
        Path(__file__).with_suffix(".json").write_bytes(raw)
    print(report["splits"],report["linguistic"],report["control"])
