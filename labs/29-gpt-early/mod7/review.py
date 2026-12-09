"""Rebuild every metric from the saved rows without importing torch or the trainer."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def target(a,b,x):
    return (a*x+b)%7


def check_plan(spec):
    order = HERE/"frozen/order.json"
    require(sha(order)==spec["order_sha256"],"order digest")
    partitions = [spec[x] for x in ("train","validation","test")]
    require([len(x) for x in partitions]==[30,6,6],"partition sizes")
    require({tuple(t) for group in partitions for t in group}==
            {(a,b) for a in range(1,7) for b in range(7)}, "missing or repeated task")
    sizes, labels = [], Counter()
    for batch in read(order):
        require(len(batch)==16,"batch size")
        k = len(batch[0][2])
        sizes.append(k)
        for i,q,support in batch:
            require(0<=i<30 and 0<=q<7 and len(support)==k,"training row")
            require(len(set(support+[q]))==k+1 and set(support)<=set(range(7)), "collision")
            require(not k or set(support)!=set(spec["support_by_query"][q][:k]), "seen support set")
            labels[target(*spec["train"][i],q)] += 1
    require(len(sizes)==2000 and all(sorted(sizes[i:i+4])==[0,1,2,4] for i in range(0,2000,4)),
            "step schedule")
    require([labels[y] for y in range(7)]==spec["train_label_histogram"],"label histogram")
    return sizes, max(range(7),key=labels.get)


def expected(spec):
    for mode,k in spec["modes"]:
        for split in ("train","validation","test"):
            for a,b in spec[split]:
                for q in range(7):
                    xs = spec["support_by_query"][q][:k]
                    pairs = [(x,target(a,b,x)) for x in xs]
                    answer = target(a,b,q)
                    require(len(set(xs+[q]))==k+1 and all(y!=answer for _,y in pairs),"eval leakage")
                    if k>=2:
                        # Enumerate all 42 rules independently of modular inversion in protocol.solve.
                        matches = [(c,d) for c in range(1,7) for d in range(7)
                                   if all(target(c,d,x)==y for x,y in pairs)]
                        require(matches==[(a,b)],"two consistent examples must identify one rule")
                    if mode=="reverse":
                        pairs = pairs[::-1]
                    elif mode=="rotate_y":
                        pairs = [(x,pairs[(i+1)%k][1]) for i,x in enumerate(xs)]
                    else:
                        require(mode=="clean","unknown control")
                    ids = [v for x,y in pairs for v in [x,7+y]]+[q]
                    yield [mode,k,split,a,b,q,ids,answer]


def summarize(rows):
    return dict(n=len(rows), hits=sum(r[0] for r in rows),
                accuracy=mean(r[0] for r in rows), nll=mean(r[1] for r in rows),
                predicted_shown_answer=sum(r[2] for r in rows),
                changes_from_clean=sum(r[3] for r in rows))


def review(folder):
    spec = read(HERE/"frozen/plan.json")
    setup = read(folder/"setup.json")
    require(sha(HERE/"frozen/plan.json")==setup["plan_sha256"],"setup plan hash")
    require(setup["order_sha256"]==spec["order_sha256"],"setup training order")
    for name in ["protocol.py","fit.py"]:
        require(sha(HERE/name)==setup["source"][name],"code digest "+name)
    seeds = setup["seeds"]
    require(seeds==read(folder/"complete.json") and (seeds==[11,23,37,53,71] or
            (len(seeds)==1 and seeds[0] in spec["seeds"])),"incomplete seed list")
    sizes,guess = check_plan(spec)
    cases = list(expected(spec))
    groups = defaultdict(list)
    per_task = []
    receipts = []
    for seed in seeds:
        run = folder/str(seed)
        receipt = read(run/"receipt.json")
        require(receipt["seed"]==seed and receipt["steps"]==2000,"seed or step")
        require(receipt["before"]==receipt["after"]!=receipt["init_sha256"],"weights or training")
        for stem in ["scores","losses"]:
            require(sha(run/(stem+".json"))==receipt[stem+"_sha256"],"changed "+stem)
        if (run/"checkpoint.pt").exists():
            require(sha(run/"checkpoint.pt")==receipt["checkpoint_sha256"],"checkpoint")
        losses = read(run/"losses.json")
        for i,(loss_row,k) in enumerate(zip(losses,sizes,strict=True),1):
            step,length,value = loss_row
            require(step==i and length==k and value>=0 and math.isfinite(value),"loss trace")
        scores = read(run/"scores.json")
        bucket = defaultdict(list)
        clean = {}
        for case,row in zip(cases,scores,strict=True):
            require(row[:-1]==case,"wrong split, support, control, or answer")
            mode,k,split,a,b,q,ids,y = case
            values = row[-1]
            require(len(values)==7 and all(math.isfinite(x) for x in values),"seven logits required")
            best = max(values)
            prediction = values.index(best)
            nll = best-values[y]+math.log(math.fsum(math.exp(s-best) for s in values))
            key = (split,a,b,q,k)
            if mode=="clean":
                clean[key] = prediction
            seen = int(7+prediction in ids[1::2])
            point = [int(prediction==y),nll,seen,int(prediction!=clean[key])]
            bucket[(split,mode,k,a,b)].append(point)
        for (split,mode,k,a,b),points in bucket.items():
            require(len(points)==7,"incomplete task")
            groups[(split,mode,k,seed)].extend(points)
            per_task.append(dict(seed=seed,split=split,mode=mode,k=k,a=a,b=b,**summarize(points)))
        receipts.append(receipt)
    require(len({r["init_sha256"] for r in receipts})==len(seeds),"duplicate initialization")
    results = []
    for split in ("train","validation","test"):
        for mode,k in spec["modes"]:
            by_seed = [dict(seed=s,**summarize(groups[(split,mode,k,s)])) for s in seeds]
            row = dict(split=split,k=k,mode=mode,by_seed=by_seed,
                       mean_accuracy=mean(r["accuracy"] for r in by_seed),
                       mean_nll=mean(r["nll"] for r in by_seed))
            if len(seeds)>1:
                row["accuracy_sample_sd"] = stdev(r["accuracy"] for r in by_seed)
            results.append(row)
    baseline = [dict(k=k,uniform=1/7,constant=guess,constant_accuracy=1/7,
                     exclude_shown_expected=1/(7-k),solver_clean_accuracy=1 if k>=2 else None)
                for k in [0,1,2,4]]
    return dict(seeds=seeds,rows_per_seed=len(cases),baselines=baseline,
                split_metrics=results,task_metrics=per_task)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=HERE/"reference")
    parser.add_argument("--save",type=Path)
    args = parser.parse_args()
    result = review(args.folder)
    if args.save:
        with args.save.open("x",encoding="utf8",newline="\n") as f:
            json.dump(result,f,separators=(",",":"),allow_nan=False)
            f.write("\n")
    print("split mode K | correct per seed | mean accuracy | mean NLL")
    for row in result["split_metrics"]:
        print(row["split"],row["mode"],row["k"],[r["hits"] for r in row["by_seed"]],
              f'{row["mean_accuracy"]:.4%}',f'{row["mean_nll"]:.6f}')
    print("Baselines:",result["baselines"])
