"""Recompute the dispatch-card results from stored scores without importing PyTorch."""
import argparse
from collections import Counter
import hashlib
import json
from math import isfinite
from pathlib import Path

from cards import DOC_START, DOC_STOP, HERE, KEYS, PLAN, SEQ_LEN, heldout_items, identity, make_cards, training_order
from span_windows import demo, inspect


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def geometry():
    checked = 0
    for length in range(1,17):
        for width in range(1,10):
            for stride in range(1,width+1):
                for a in range(length):
                    for b in range(a+1,length+1):
                        info=inspect(length,width,stride,a,b)
                        visible=bool(info["containing"])
                        require(visible == (b <= a//stride*stride + width), "window enumeration differs")
                        require(b-a > width-stride+1 or visible, "guaranteed span was lost")
                        checked+=1
    require(demo()["independent_inclusive"]==[8,7] and demo()["answer"]=="蓝舟","wrong endpoint example")
    return checked


def audit_mode(folder, test, mode, expected):
    rows = [json.loads(line) for line in (folder/(mode+".jsonl")).read_bytes().splitlines()]
    seen = set()
    successes = Counter()
    by_card = Counter()
    answers = [set() for _ in test]
    counts = Counter()
    lookup_exact = 0
    for record, sample in zip(rows,heldout_items(test,mode),strict=True):
        index,variant,key,(ids,a,b,row) = sample
        matching_keys = [p for p in range(DOC_START,DOC_STOP,3) if ids[p]==ids[2]]
        require(len(matching_keys)==1,"ambiguous card key")
        lookup_exact += (matching_keys[0]+1,matching_keys[0]+2)==(a,b)
        require([index,variant,key,row] == [record[k] for k in ("card","variant","query_key","target_row")], "request identity differs")
        require([a,b]==record["target"] and (index,variant) not in seen,"target or request repeated")
        seen.add((index,variant))
        left,right = record["start_scores"],record["end_scores"]
        require(len(left)==len(right)==SEQ_LEN and all(map(isfinite,left+right)),"invalid endpoint scores")
        # An independent enumeration visits the end before the start. The last two keys resolve ties.
        _,ni,nj=max((left[i]+right[j],-i,-j) for j in range(DOC_START,DOC_STOP)
                    for i in range(max(DOC_START,j-PLAN["max_answer_tokens"]+1),j+1))
        i,j=-ni,-nj
        s,e=left.index(max(left)),right.index(max(right))
        require(record["selected"]==[i,j] and record["independent"]==[s,e],"saved prediction differs")
        mid_start=DOC_START+3*PLAN["center_zero_based_row"]+1
        counts["exact"]+=(i,j)==(a,b)
        counts["independent_exact"]+=(s,e)==(a,b)
        counts["independent_illegal"]+=not (DOC_START<=s<=e<DOC_STOP and e-s+1<=PLAN["max_answer_tokens"])
        counts["predict_middle_code"]+=(i,j)==(mid_start,mid_start+1)
        counts["middle_baseline_exact"]+=a==mid_start
        successes[row]+=(i,j)==(a,b)
        by_card[index]+=(i,j)==(a,b)
        answers[index].add((i,j))
    total=len(test)*KEYS
    result=dict(requests=total,**counts,correct_by_row=[successes[i] for i in range(KEYS)],
                requests_by_row=[len(test)]*KEYS,
                cards_all_five_correct=sum(by_card[k]==KEYS for k in range(len(test))),
                cards_with_five_distinct_predictions=sum(len(x)==KEYS for x in answers))
    require(len(rows)==len(seen)==total and result==expected,"saved group counts differ")
    require(lookup_exact==total,"source lookup failed")
    result["literal_lookup_exact"] = lookup_exact
    result["distinct_spans_histogram_per_card"] = [sum(len(x)==k for x in answers) for k in range(1,KEYS+1)]
    return result


def audit(root):
    train,test=make_cards()
    require(len(set(c[0] for c in train+test))==len(train)+len(test),"code mapping overlaps between cards")
    init={}
    summary=[]
    for seed in PLAN["seeds"]:
        for layout in PLAN["layouts"]:
            folder=root/f"{layout}-{seed}"
            report=read(folder/"run.json")
            require((seed,layout)==(report["seed"],report["layout"]),"wrong run")
            require(report["train_cards_sha256"]==identity(train) and report["test_cards_sha256"]==identity(test),"card identity differs")
            for base,files in [(HERE,report["sources"]),(folder,report["files"])]:
                for name,expected in files.items():
                    require(Path(name).name==name and sha(base/name)==expected,"file differs: "+name)
            init.setdefault(seed,report["initial_tensor_sha256"])
            require(init[seed]==report["initial_tensor_sha256"],"unpaired initialization")
            logs=read(folder/"updates.json")
            batch=PLAN["batch_size"]; per_epoch=len(train)//batch
            required_rows=Counter()
            for epoch in range(PLAN["epochs"]):
                order=training_order(len(train),epoch)
                for group in range(per_epoch):
                    idx=epoch*per_epoch+group
                    row=logs[idx]
                    ids=order[group*batch:(group+1)*batch]
                    require(row["update"]==idx+1 and row["epoch"]==epoch+1 and row["card_ids"]==ids and isfinite(row["loss"]),
                            "training schedule differs")
                    for k in ids:
                        target=PLAN["center_zero_based_row"] if layout=="center" else (k//KEYS+epoch)%KEYS
                        required_rows[target]+=1
            require(len(logs)==report["updates"]==per_epoch*PLAN["epochs"] and
                    [required_rows[i] for i in range(KEYS)]==report["train_shown_by_row"],"training coverage differs")
            results={m:audit_mode(folder,test,m,report["evaluations"][m]) for m in ("move_record","change_query")}
            summary.append(dict(seed=seed,layout=layout,updates=len(logs),results=results))
    return dict(interval_checks=geometry(),runs=summary)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observed",type=Path,default=Path("observed"))
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    result=audit(args.observed)
    if args.json:
        print(json.dumps(result,ensure_ascii=False))
    else:
        print("位置区间检查",result["interval_checks"])
        print("种子  训练位置  移动记录正确数/500  只换问题正确数/500  移动五次全对卡数/100")
        for row in result["runs"]:
            a,b=(row["results"][mode] for mode in ("move_record","change_query"))
            print(row["seed"],row["layout"],a["exact"],b["exact"],a["cards_all_five_correct"])
