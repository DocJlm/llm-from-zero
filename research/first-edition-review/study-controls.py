"""Rebuild the forecast, loss bounds and timed examples using the reader's archive."""
from decimal import Decimal, localcontext
from importlib import import_module
from itertools import combinations
from math import isclose
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE,ROOT,digest,read,write

S = "study-controls"
OLD = "85dfe712df3f8824d315ce89c767b04ba9d597eb"
PREDICTED = "bc2345354a96d0718a55be8b367ef93f0ac6e6b1"
F = "labs/41-architecture-scaling/forecast"
R = "labs/191-answer-routing/missing_scores.py"
A = "labs/104-audio-inputs/overlap.py"
base = import_module("scoring-evidence")
prev = import_module("token-fields")
stage = prev.stage


def bind_stage():
    stage.STEM=S
    stage.RECEIPT=HERE/(S+"-stage.json")


bind_stage()


def sources(folder,mode):
    try:
        previous = HERE/"token-fields-sources.json"
        result = prev.sources(folder,"staged")
        assert result == read(previous)
        result = dict(result,previous_receipt=digest(previous))
        dest=HERE/(S+"-sources.json")
        if mode=="ordinary":
            write(dest,result)
        else:
            assert read(dest)==result
        return result
    finally:
        bind_stage()


def independent_fit(view):
    # Equal-weight least squares via pairwise differences, independently of forecast.fit.
    errors = {k:[] for k in view["mae"]}
    with localcontext() as context:
        context.prec = 50
        for item in view["series"]:
            obs = [Decimal(str(v)) for v in item["measurements"]]
            for key,target in item["estimates"].items():
                if key=="last":
                    answer=obs[3]
                else:
                    def x(step):
                        return 1/(Decimal(step).sqrt() if key=="inverse_sqrt" else Decimal(step))
                    a=[x(k) for k in [16,32,48,64]]
                    pairs=list(combinations(range(4),2))
                    slope=sum((a[i]-a[j])*(obs[i]-obs[j]) for i,j in pairs)/sum((a[i]-a[j])**2 for i,j in pairs)
                    answer=(sum(obs[:4])-slope*sum(a))/4+slope*x(128)
                assert abs(answer-Decimal(str(target)))<Decimal("1e-12")
                errors[key].append(abs(answer-obs[-1]))
        assert all(len(v)==5 and isclose(float(sum(v)/5),view["mae"][k],abs_tol=1e-12,rel_tol=0)
                   for k,v in errors.items())


def replay(folder,train):
    with TemporaryDirectory() as td:
        cwd,archive = base.archive(folder,Path(td).resolve(),S)
        view=read(cwd/"docs/.vitepress/theme/data/study-controls.json")
        def call(*args,err=None,torch=False):
            return base.command(cwd,list(args),standard=not torch,fail=err)
        prediction=F+"/predicted.json"
        assert subprocess.check_output(["git","show",PREDICTED+":"+prediction],cwd=ROOT)==(cwd/prediction).read_bytes()
        assert F+"/observed.json" not in subprocess.check_output(["git","ls-tree","-r","--name-only",PREDICTED,"--",F],cwd=ROOT).decode().splitlines()
        assert json.loads(call(F+"/forecast.py","check",F))==view["mae"]
        independent_fit(view)
        assert json.loads(call(A))==json.loads(call(A,"--make","rendered"))==view["clips"]
        assert [v["ms"] for v in view["clips"]]==[0,200,0]
        assert json.loads(call(R,"--saved"))==view["assignments"]
        assert json.loads(call(R,"--long","ABJ"))["all_short"]==[5,8]
        call(R,"--long","AAB",err="ValueError")
        repeated={}
        if train:
            call(F+"/forecast.py","predict","new",torch=True)
            call(F+"/forecast.py","score","new",torch=True)
            for name in ["predicted","observed"]:
                row=read(cwd/"new"/(name+".json"))
                original=read(cwd/F/(name+".json"))
                # Each run has a new timestamp, hence the hash of the new prediction also differs.
                assert row["runs"]==original["runs"]
                repeated[name]=dict(at=row["at"],sha256=digest(cwd/"new"/(name+".json")))
            assert row["mae"]==original["mae"] and row["prediction_sha256"]==repeated["predicted"]["sha256"]
        bad=read(cwd/prediction)
        bad["runs"][0]["estimates"]["inverse_sqrt"]["predicted"] += 0.01
        write(cwd/prediction,bad)
        call(F+"/forecast.py","check",F,err="estimate changed")
        return dict(archive=archive,original_prediction=PREDICTED,mae=view["mae"],clips=view["clips"],
                    assignments=view["assignments"],bad_route_and_modified_forecast_rejected=True,
                    regenerated_training=repeated)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1]=="replay":
        result=replay(ROOT/"docs/public/labs"/S,True)
        write(HERE/(S+"-replay.json"),result)
        print(result["archive"],result["mae"],result["regenerated_training"])
    elif sys.argv[1]=="bind":
        base.base.bind(S,S)
    elif sys.argv[1]=="stage":
        stage.build()
    elif sys.argv[1]=="sources":
        print(sources(Path(sys.argv[2]),sys.argv[3]))
    else:
        raise ValueError(sys.argv[1:])
