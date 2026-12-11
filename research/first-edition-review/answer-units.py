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
