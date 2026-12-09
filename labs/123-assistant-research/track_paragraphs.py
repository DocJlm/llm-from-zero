"""Replay fixed paragraph budgets first. Use the answer key only after packets are selected."""
import argparse
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

SOURCE = Path(__file__).with_name("paragraphs.json")
LOCK = "cbf25e9da176384339c9e7c7ccc6f9168f903a15b7892cd72ed81db680822d75"
POLICIES = ("atomic","adjacent")
SPLITS = ("all","development","confirmation")


def admit(documents, hits, policy, budget):
    if policy not in POLICIES:
        raise ValueError("unknown packing policy")
    index = {}
    for chunks in documents.values():
        for i,(cid,text) in enumerate(chunks):
            if cid in index:
                raise ValueError("duplicate paragraph")
            index[cid] = chunks,i
    decisions, kept, used, stopped = [], [], 0, False
    for rank,cid in enumerate(hits,1):
        chunks,i = index[cid]
        width = int(policy=="adjacent")
        unit = chunks[max(i-width,0):i+width+1]
        new = [(k,s) for k,s in unit if k not in kept]
        size = sum(len(text.encode("utf8")) for _,text in new)
        needed = {"max_items":len(kept)+len(new),"max_text_utf8":used+size}
        over = [k for k in needed if needed[k]>budget[k]]
        if stopped:
            status = "after_budget_cut"
        elif not new:
            status = "duplicate"
        elif over:
            status,stopped = "budget_exceeded",True
        else:
            status = "retained"
        row = dict(rank=rank,hit=cid,unit=[k for k,_ in unit],fresh=[k for k,_ in new],
                   fresh_text_utf8=size,status=status,limits=over if status=="budget_exceeded" else [],
                   before=[len(kept),used],would_need=None if status=="after_budget_cut" else list(needed.values()))
        decisions.append(row)
        if status=="retained":
            kept.extend(row["fresh"])
            used += size
    return dict(kept=kept,bytes=used,decisions=decisions)


def score(packets, refs, split):
    if split not in SPLITS or packets.keys()!=refs.keys():
        raise ValueError("invalid split or unmatched questions")
    uses = defaultdict(list)
    complete = answerable = wanted = covered = unknown = warned = 0
    macro = Fraction()
    questions = {}
    for qid,ref in refs.items():
        if split!="all" and ref["split"]!=split:
            continue
        have = packets[qid]["kept"]
        required = ref["required"]
        if len(required)!=len(set(required)) or bool(required)!=ref["answerable"]:
            raise ValueError("unexpected reference set")
        if not required:
            unknown += 1
            present = ref["limitation"] in have
            warned += present
            questions[qid] = dict(complete=None,limitation=present,found=[])
            continue
        found = [cid for cid in required if cid in have]
        for cid in required:
            uses[cid].append(dict(question=qid,present=cid in have))
        questions[qid] = dict(complete=required==found,limitation=None,found=found)
        complete += required==found
        answerable += 1
        wanted += len(required)
        covered += len(found)
        macro += Fraction(len(found),len(required))
    return dict(complete=[complete,answerable],hits=[covered,wanted],
                once_anywhere=[sum(any(v["present"] for v in rows) for rows in uses.values()),len(uses)],
                mean_coverage=str(macro/answerable) if answerable else None,
                limitation=[warned,unknown], questions=questions, uses=dict(uses))


def analyze(source):
    packets = {method:{qid:admit(source["documents"],q["hits"],method,source["budget"])
                        for qid,q in source["questions"].items()} for method in POLICIES}
    summary = {name:{method:score(packets[method],source["evaluation"],name)
                     for method in POLICIES} for name in SPLITS}
    return packets,summary


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=SPLITS, default="all")
    parser.add_argument("--paragraph", help="show which question actually received this required paragraph")
    parser.add_argument("--question", help="show packing steps of one question")
    args = parser.parse_args()
    raw = SOURCE.read_bytes()
    if sha256(raw).hexdigest()!=LOCK:
        raise ValueError("expected the unmodified paragraph exercise")
    packets,scores = analyze(json.loads(raw))
    out = {}
    for policy in POLICIES:
        table = scores[args.split][policy]
        out[policy] = {k:v for k,v in table.items() if k not in ("questions","uses")}
        if args.paragraph:
            if args.paragraph not in table["uses"]:
                parser.error("paragraph not required in this split")
            out[policy]["uses"] = table["uses"][args.paragraph]
        if args.question:
            if args.question not in table["questions"]:
                parser.error("question not in this split")
            out[policy]["steps"] = packets[policy][args.question]["decisions"]
    print(json.dumps(out,indent=2,ensure_ascii=False))
