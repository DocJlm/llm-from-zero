"""Reconcile the downloaded workbook, the fixed visual controls and the source counts."""
from collections import Counter
from fractions import Fraction
from importlib import import_module
from itertools import combinations, product
import json
from math import comb,prod
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from part17_reader_zip import ROOT,HERE,read,digest,write

S="answer-units"
PREV="study-controls"
base=import_module("scoring-evidence")
old=import_module("token-fields")
stage=old.stage
data_file="docs/.vitepress/theme/data/answer-units.json"
app="labs/180-card-ballots/answer_units.py"


def set_review():
    stage.STEM=S
    stage.RECEIPT=HERE/(S+"-stage.json")


set_review()


def independent(view):
    # Build four rows of binomial multiplicities instead of iterating whole masks.
    counts=Counter()
    for sizes in product(range(5),repeat=4):
        counts[(sum(sizes),4-sizes.count(0),sizes.count(4))]+=prod(comb(4,k) for k in sizes)
    actual={(row["correct"],a,b):n for row in view["votes"]["masks"] for a,b,n in row["joint"]}
    assert actual==counts and sum(counts.values())==65536
    # Independent ordered subsets: use the omitted index and explicitly resolve tied winners.
    repeat=[]
    for row in view["votes"]["cards"]:
        outcomes=[]
        for skip in range(5):
            answers=[x for i,x in enumerate(row["slots"]) if i!=skip and x is not None]
            gold=row["gold"]
            leaders={a for a in answers if all(answers.count(a)>=answers.count(b) for b in answers)}
            tied=[a for a in answers if a in leaders] or [None]
            outcomes.append([1,int(gold in answers),int(tied[0]==gold),int(tied[-1]==gold),int(answers==[gold]*4)])
        assert [sum(c) for c in zip(*outcomes)]==row["draws"][0]
        repeat.append(row["slots"].count(row["gold"])**4)
    assert sum(repeat)==view["votes"]["totals"][2][4]
    return dict(binary_tables=sum(counts.values()),different_counts=len(counts),with_replacement_all_right=repeat)


def from_archive(work,online=False):
    with TemporaryDirectory() as tmp:
        cwd,archive=base.archive(work,Path(tmp).resolve(),S)
        view=read(cwd/data_file)
        oracle=independent(view)
        checks={}
        def call(*args,fail=None,network=False,optional=False):
            return base.command(cwd,[app,*args],standard=not optional,network=network,fail=fail)
        for group in ("votes","charts","tokens"):
            assert json.loads(call(group))==view[group]
        call("charts","--sizes","2,2",fail="invalid or repeated size")
        call("votes","--correct","17",fail="invalid choice")
        call("tokens","--example","6",fail="invalid choice")
        cache=cwd/".references/answer-units-20261211"
        assert not cache.exists()
        manifest=read(cwd/"research/manifests/answer-units-20261211.json")
        for key in ("charts","tokens"):
            kwargs={"optional":key=="tokens"}
            call(key,"--replay",fail="FileNotFoundError",**kwargs)
            files={name:item for name,item in manifest.items() if item["group"]==key}
            if online:
                assert json.loads(call(key,"--fetch",network=True,**kwargs))==view[key]
            else:
                cache.mkdir(parents=True,exist_ok=True)
                for name in files:
                    copyfile(ROOT/".references/answer-units-20261211"/name,cache/name)
            assert all(digest(cache/name)==item["sha256"] for name,item in files.items())
            assert json.loads(call(key,"--replay",**kwargs))==view[key]
            damaged=cache/next(iter(files))
            damaged.write_bytes(b"changed")
            call(key,"--replay",fail="cache mismatch",**kwargs)
            checks[key]=dict(files=len(files),bytes=sum(item["bytes"] for item in files.values()),
                             missing_and_bad_refused=True)
        return dict(archive=archive,oracle=oracle,retrieved=online,checks=checks,
                    invalid_values_refused=True,view=digest(cwd/data_file))


def sources(folder,mode):
    try:
        result=old.sources(folder,"staged")
        previous=HERE/(PREV+"-sources.json")
        first=read(previous)
        assert first==dict(result,previous_receipt=digest(HERE/"token-fields-sources.json"))
        report=dict(result,previous_receipt=digest(previous))
        dest=HERE/(S+"-sources.json")
        if mode=="ordinary":
            write(dest,report)
        else:
            assert read(dest)==report
        panels(folder,mode)
        return report
    finally:
        set_review()


def panels(folder,mode):
    result=import_module("exercise-entries").audit(folder)
    previous=read(HERE/(PREV+"-entries.json"))
    extras={"course":(1,[]),"lab":(1,["labs/shelf-chart"]),
            "paper":(9,["papers/o1-learning-to-reason","papers/deepseek-r1","papers/chartqa"]),
            "model":(8,["models/openai-reasoning","models/deepseek-r1","models/claude-vision"])}
    assert result["literal_backticks"]==[] and result["media_only"]==previous["media_only"]
    for kind,(count,slugs) in extras.items():
        for key in ("authored","questions"):
            assert result["categories"][kind][key]==previous["categories"][kind][key]+count
        assert result["without_panels"][kind]==[v for v in previous["without_panels"][kind] if v not in slugs]
    path=HERE/(S+"-entries.json")
    if mode=="ordinary":
        write(path,result)
    else:
        assert read(path)==result
    print(mode,result["categories"],flush=True)


def browser(cli,port,mode):
    work=ROOT/"tmp"/(S+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    data=read(ROOT/data_file)
    template=HERE/(S+".js")
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix(),view=data)
    script=work/"run.js"
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),"utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    assert len(ui["layouts"])==36 and len(ui["transfers"])==45 and len(ui["routes"])==8
    assert sum(n for s,n in ui["questions"])==18*3 and len(ui["questions"])==7*3
    assert len(ui["downloads"])==3
    assert len(ui["masks"])==55
    expected=sorted([row["correct"],a,b,comb(16,row["correct"]),n] for row in data["votes"]["masks"]
                    for a,b,n in row["joint"])
    assert sorted(ui["masks"])==expected
    assert len(ui["votes"])==41
    for n,(counts,widths,message) in enumerate(ui["votes"]):
        assert counts==[24,n,40-n]
        assert all(abs(x-100*k/64)<.001 for x,k in zip(widths,counts,strict=True))
        assert ("并列" if n in (16,24) else "答对" if 16<n<24 else "答错") in message
    assert len(ui["units"])==32
    derived=data["charts"]
    for mask,values in ui["units"]:
        assert {v["key"] for v in values}==set(derived["totals"])
        for v in values:
            key=v["key"]
            got=sum(g[key] for g in derived["by_size"] if mask & (1<<(g["count"]-1)))
            total=derived["totals"][key]
            assert [got,total]==v["ratio"],(mask,key,got,total,v)
            assert abs(v["rate"]-got*100/total)<.00501 and abs(v["bar"]-got*100/total)<.001
    run=from_archive(work)
    for name in ["deepseek-r1","o1-learning-to-reason"]:
        assert digest(work/(name+".zip"))==run["archive"]["sha256"]
    ui.update(replay=run,script=digest(template),screenshots={
        f"{name}-{w}":digest(work/f"{name}-{w}.png") for name in ("ballots","weight","vote","tokens")
        for w in (320,390,1280)})
    if mode!="ordinary":
        other=read(HERE/(S+"-ordinary-browser.json"))
        for k in ui:
            if k not in ("screenshots","returns"):
                assert ui[k]==other[k],k
    write(HERE/(S+"-"+mode+"-browser.json"),ui)
    print(mode,len(ui["masks"]),len(ui["transfers"]),len(ui["votes"]),len(ui["units"]),
          [(x["width"],x["after"]-x["before"]) for x in ui["returns"]],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1]=="replay":
        report=from_archive(ROOT/"docs/public/labs"/S,True)
        write(HERE/(S+"-replay.json"),report)
        print(report)
    elif sys.argv[1]=="bind":
        base.base.bind(S,S)
    elif sys.argv[1]=="stage":
        stage.build()
    elif sys.argv[1]=="browser":
        browser(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif sys.argv[1]=="sources":
        print(sources(Path(sys.argv[2]),sys.argv[3]))
    else:
        raise ValueError(sys.argv[1:])
