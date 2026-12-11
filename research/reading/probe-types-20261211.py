"""Give each form equal weight or give each position equal weight, using the same predictions."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha256
from importlib import import_module
import io
import json
from pathlib import Path

base=import_module("probe-controls-20261211")
HERE=Path(__file__).resolve().parent
MANIFEST=HERE.parent/"manifests/probe-controls-20261211.json"
HISTORY=HERE/"probe-controls-20261211.json"


def summarize(gold,words):
    examples=sum(sum(gold[w].values()) for w in words)
    correct=sum(gold[w][True] for w in words)
    per_type=sum((Fraction(gold[w][True],sum(gold[w].values())) for w in words),Fraction())
    return dict(positions=examples,types=len(words),hits=correct,position_acc=correct/examples,
                type_acc=float(per_type/len(words)),perfect_types=sum(not gold[w][False] for w in words))


def grade(inputs,outputs,reference,train_tags):
    counts=defaultdict(Counter)
    all_train=Counter()
    for obs,tags in zip(inputs[0],outputs[0],strict=True):
        for w,t in zip(obs.sentence,tags,strict=True):
            all_train[t]+=1
            counts[w][t]+=1
    def vote(c):
        return sorted(c,key=lambda v:(-c[v],v))[0]
    default=vote(all_train)
    assert default==reference["fallback"]
    lookup={w:vote(c) for w,c in counts.items()}
    reports={}
    for text,observations,labels in zip(("dev","test"),inputs[1:],outputs[1:],strict=True):
        gold=defaultdict(Counter)
        for obs,tags in zip(observations,labels,strict=True):
            for w,t in zip(obs.sentence,tags,strict=True):
                gold[w][lookup.get(w,default)==t]+=1
        words=set(gold)
        known=words & set(lookup)
        multi={w for w in known if len(train_tags[w])>1}
        groups={"all":words,"seen":known,"unseen":words-known,
                "single_train_tag":known-multi,"several_train_tags":multi}
        result={k:summarize(gold,v) for k,v in groups.items()}
        for key,group in result.items():
            if key not in ("all","seen","unseen"):
                continue
            target=reference["result"][text]
            if key!="all":
                target=target[key]
            assert group["hits"]==target["correct"] and group["positions"]==target["total"]
        reports[text]=result
    return reports,counts


def run():
    versions=json.loads(MANIFEST.read_bytes())
    history=json.loads(HISTORY.read_bytes())
    attachments={r["path"]:r for r in versions["corpus"]["files"]}
    samples=[base.corpus(base.checked(base.CACHE/"data"/f,attachments[f]))
             for f in ("en_ewt-ud-train.conllu","en_ewt-ud-dev.conllu","en_ewt-ud-test.conllu")]
    tags=[[o.xpos_sentence for o in sample] for sample in samples]
    training=defaultdict(Counter)
    for o in samples[0]:
        for word,pos in zip(o.sentence,o.xpos_sentence,strict=True):
            training[word][pos]+=1
    truth,copy=grade(samples,tags,history["linguistic"],training)
    assert copy==training
    control=base.control_class(versions)
    controls={}
    for record in history["control"]:
        seed=record["seed"]
        with redirect_stdout(io.StringIO()):
            task=control({"seed":seed,"probe":{"misc":{"corrupted_token_percent":1.0}}})
            task.prepare(*samples)
        mapped=json.dumps(sorted(task.rand_type_vocab.items()),ensure_ascii=False,separators=(",",":")).encode()
        assert sha256(mapped).hexdigest()==record["mapping_sha256"]
        labels=[[[int(x) for x in task.labels(o).tolist()] for o in sample] for sample in samples]
        score,training_control=grade(samples,labels,record,training)
        assert all(len(c)==1 for c in training_control.values())
        for name in ("dev","test"):
            for group in score[name]:
                a,b=truth[name][group],score[name][group]
                assert (a["types"],a["positions"])==(b["types"],b["positions"])
                b["gap_by_position"]=a["position_acc"]-b["position_acc"]
                b["gap_by_type"]=a["type_acc"]-b["type_acc"]
        controls[str(seed)]=score
    return dict(manifest=sha256(MANIFEST.read_bytes()).hexdigest(),history=sha256(HISTORY.read_bytes()).hexdigest(),
                torch=str(base.torch.__version__),numpy=base.np.__version__,truth=truth,control=controls,
                scope="Same training-only votes and fixed control seeds. Per-form accuracy is hits divided by count for each form, then averaged over distinct forms of this split. Punctuation retained. No contextual model.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",action="store_true")
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new report file")
    if args.fetch:
        base.fetch_inputs()
    result=run()
    with args.out.open("xb") as out:
        out.write((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(result["truth"]["dev"]["all"])
    print(result["control"]["17"]["dev"]["all"])
