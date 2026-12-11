"""Reader checks for answer slots, ChartQA row weights and tokenizer IDs. No model execution."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, permutations, product
import json
from math import comb
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCES = ROOT/"research/manifests/answer-units-20261211.json"
CACHE = ROOT/".references/answer-units-20261211"
SAVED = ROOT/"docs/.vitepress/theme/data/answer-units.json"
PROMPTS = ["把书放回架上。","A1 + A2 = 3","A\u0301","Á","<｜begin▁of▁sentence｜>"]


def read(path):
    return json.loads(path.read_bytes())


def require(test, name):
    if not test:
        raise ValueError(name)


def originals(folder, group, fetch):
    output = {}
    for name,item in read(SOURCES).items():
        if item["group"] != group:
            continue
        require(Path(name).name==name and name.endswith(".json"),"bad filename")
        file = folder/name
        if fetch and not file.exists():
            from urllib.request import urlopen
            with urlopen(item["url"],timeout=60) as response:
                data = response.read(item["bytes"]+1)
            require(len(data)==item["bytes"] and sha256(data).hexdigest()==item["sha256"],"download mismatch "+name)
            file.parent.mkdir(parents=True,exist_ok=True)
            with file.open("xb") as target:
                target.write(data)
        data = file.read_bytes()
        require(len(data)==item["bytes"] and sha256(data).hexdigest()==item["sha256"],"cache mismatch "+name)
        output[name.removesuffix(".json")] = data
    return output


def possible():
    # Each array is a whole mask of 16 distinct answer slots. No probability model is imposed.
    combos = [Counter() for _ in range(17)]
    for bits in range(1<<16):
        counts = [(bits>>shift & 15).bit_count() for shift in (0,4,8,12)]
        combos[sum(counts)][(sum(n>0 for n in counts),counts.count(4))] += 1
    table = []
    for k,counts in enumerate(combos):
        a,b = zip(*counts)
        require(sum(counts.values())==comb(16,k),"mask count")
        require((min(a),max(a))==((k+3)//4,min(k,4)),"coverage bounds")
        require((min(b),max(b))==(max(0,k-12),k//4),"all-four bounds")
        table.append(dict(correct=k,covered=[min(a),max(a)],perfect=[min(b),max(b)],
                          joint=[[x,y,c] for (x,y),c in sorted(counts.items())]))
    return table


def ballot_rules():
    vote = run_path(str(HERE/"run.py"))["aggregate"]
    def record(xs,gold):
        tally = Counter(x for x in xs if x is not None)
        leaders = [x for x,n in tally.items() if n==max(tally.values())]
        first = vote(xs,"vote")
        last = vote(xs[::-1],"vote")
        require(first==next((x for x in xs if x in leaders),None),"first")
        require(last==next((x for x in reversed(xs) if x in leaders),None),"last")
        return [gold in xs,first==gold,last==gold,all(x==gold for x in xs)]
    def score(groups,gold):
        rows = [record(xs,gold) for xs in groups]
        return [len(rows),*(sum(col) for col in zip(*rows))]
    cards=[]
    for card in read(HERE/"cards.json"):
        answers = card["ordered_labels"]
        gold = card["printed_label"]
        require(len(answers)==5 and gold is not None,"slots")
        draws = [score(g,gold) for g in (combinations(answers,4),permutations(answers,4),
                                           product(answers,repeat=4))]
        cards.append(dict(name=card["card"],gold=gold,slots=answers,draws=draws))
    totals = [[sum(c["draws"][i][j] for c in cards) for j in range(5)] for i in range(3)]
    return dict(columns=["groups","covered","first_tie","last_tie","perfect"],
                cards=cards,totals=totals,masks=possible())


def charts(files):
    groups = defaultdict(list)
    duplicates = defaultdict(list)
    by_split = {}
    for split in ("human","augmented"):
        data = json.loads(files["test_"+split])
        by_split[split] = Counter(x["imgname"] for x in data)
        for i,item in enumerate(data):
            require(set(item)=={"imgname","query","label"} and
                    all(isinstance(v,str) for v in item.values()),"row fields")
            triple=tuple(item[k] for k in ("imgname","query","label"))
            groups[item["imgname"]].append(triple)
            duplicates[triple].append([split,i])
    repeated = [idx for idx in duplicates.values() if len(idx)>1]
    rows = []
    for n in sorted(set(map(len,groups.values()))):
        selected = [a for a in groups.values() if len(a)==n]
        rows.append(dict(count=n,images=len(selected),questions=n*len(selected),
                         distinct=sum(len(set(block)) for block in selected)))
    seen = set(by_split["human"]) & set(by_split["augmented"])
    interaction = Counter((by_split["human"][k],by_split["augmented"][k]) for k in seen)
    totals = {key:sum(row[key] for row in rows) for key in ("images","questions","distinct")}
    require(totals["distinct"]==len(duplicates),"row identity")
    weights = [Fraction(row["images"],totals["images"])-Fraction(row["questions"],totals["questions"])
               for row in rows]
    gap=sum(w for w in weights if w>0)
    require(max(abs(sum(w*b for w,b in zip(weights,bits))) for bits in product((0,1),repeat=len(rows)))==gap,
            "maximum image vs question weighting gap")
    return dict(totals=totals,by_size=rows,repeat_locations=repeated,
                shared=[[a,b,n] for (a,b),n in sorted(interaction.items())],max_gap=str(gap))


def tokens(files):
    import tokenizers
    from tokenizers import Tokenizer
    objects={key:json.loads(raw) for key,raw in files.items()}
    require(objects["student"]["model"]==objects["base"]["model"],"student model")
    vocab={k:v["model"]["vocab"] for k,v in objects.items()}
    for table in vocab.values():
        require(set(table.values())==set(range(len(table))),"vocab IDs")
    a,b=vocab["teacher"],vocab["student"]
    common=a.keys() & b.keys()
    same=sorted(a[x] for x in common if a[x]==b[x])
    tools={key:Tokenizer.from_str(data.decode("utf8")) for key,data in files.items()}
    def interpret(tool, ids):
        missing=[i for i in ids if tool.id_to_token(i) is None]
        if missing:
            return dict(missing=missing,text=None)
        return dict(missing=[],text=tool.decode(ids,skip_special_tokens=False))
    rows=[]
    for text in PROMPTS:
        item={}
        for src in ("teacher","student","base"):
            tool=tools[src]
            ids=tool.encode(text,add_special_tokens=False).ids
            item[src]=dict(ids=ids,decode={k:interpret(t,ids) for k,t in tools.items()})
        rows.append(dict(input=text,versions=item))
    return dict(package=tokenizers.__version__,base_counts={k:len(v) for k,v in vocab.items()},
                backend_counts={k:v.get_vocab_size() for k,v in tools.items()},
                shared=len(common),same_ids=same,rows=rows)


def weigh(result,sizes):
    picked = [int(x) for x in sizes.split(",")] if sizes else []
    valid={r["count"] for r in result["by_size"]}
    require(len(picked)==len(set(picked)) and set(picked)<=valid,"invalid or repeated size")
    return {k:dict(numerator=sum(r[k] for r in result["by_size"] if r["count"] in picked),
                   denominator=n) for k,n in result["totals"].items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task",choices=["votes","charts","tokens"])
    parser.add_argument("--sizes",help="credit every row in the specified original image groups, e.g. 2,3")
    parser.add_argument("--correct",type=int,choices=range(17))
    parser.add_argument("--example",type=int,choices=range(1,len(PROMPTS)+1))
    parser.add_argument("--cache",type=Path,default=CACHE)
    source=parser.add_mutually_exclusive_group()
    source.add_argument("--fetch",action="store_true",help="download missing originals and recompute")
    source.add_argument("--replay",action="store_true",help="recompute from local originals")
    args=parser.parse_args()
    for flag,kind in [(args.sizes,"charts"),(args.correct,"votes"),(args.example,"tokens")]:
        if flag is not None and args.task!=kind:
            parser.error("option belongs to "+kind)
    saved=read(SAVED)[args.task]
    if args.task=="votes":
        if args.fetch or args.replay:
            parser.error("votes already uses local inputs")
        result=ballot_rules()
    elif args.fetch or args.replay:
        files=originals(args.cache,args.task,args.fetch)
        result=(charts if args.task=="charts" else tokens)(files)
    else:
        result=saved
    require(result==saved,"results differ; check inputs and package version")
    if args.correct is not None:
        result=result["masks"][args.correct]
    if args.sizes is not None:
        result=weigh(result,args.sizes)
    if args.example is not None:
        result=result["rows"][args.example-1]
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
