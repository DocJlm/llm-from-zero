"""Independent scalar, browser module, original pipeline, and optimizer checks."""
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,read,digest,write

LAB=ROOT/"labs/193-microbatch-reduction"
RECORD=ROOT/"research/reading/microbatch-steps-20261211"
MODULE=ROOT/"docs/.vitepress/theme/utils/microbatch-directions.mjs"
sys.path.insert(0,str(LAB))
import step_math as lab


def expected():
    net,spec=lab.load()
    lr=spec["optimizers"]["sgd"]["lr"]
    return [lab.compare(net,format(i,"08b"),lr) for i in range(1,256)]


def calculate():
    net,spec=lab.load()
    ours=expected()
    node="""
import {compareSteps} from './docs/.vitepress/theme/utils/microbatch-directions.mjs'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const net=JSON.parse(readFileSync('labs/193-microbatch-reduction/plan.json'))
const frozen=JSON.stringify(net)
const all=Array.from({length:256},(_,i)=>compareSteps(net,i.toString(2).padStart(8,'0'),.01))
for (const bits of ['', '1111','12345678','000000000','Ａ1234567',12345678,null]) {
  assert.throws(()=>compareSteps(net,bits,.01),RangeError)
}
for(const rate of [0,-1,Infinity,NaN]) assert.throws(()=>compareSteps(net,'11111111',rate),RangeError)
assert.equal(frozen,JSON.stringify(net))
console.log(JSON.stringify(all))
"""
    results=json.loads(subprocess.check_output(["node","--input-type=module","-e",node],cwd=ROOT))
    assert len(results)==256
    assert results[0]==dict(total=0,active=0,counts=[0]*4,divisors=[None]*8)
    errors={k:[] for k in ["gradients","before","after","dot","cosine","updated","archived_cosine"]}
    old=read(ROOT/"research/reading/microbatch-angle-20261211.json")
    def check(name,a,b):
        if type(a) is list:
            for x,y in zip(a,b,strict=True):
                check(name,x,y)
        else:
            errors[name].append(abs(a-b))
            assert errors[name][-1]<1e-12
    for j,(a,b) in enumerate(zip(ours,results[1:],strict=True)):
        assert a["counts"]==b["counts"] and b["total"]==sum(a["counts"])
        assert b["active"]==sum(n>0 for n in a["counts"])
        assert b["divisors"]==[[x[1],y[1]] if x else None for x,y in (pair or (None,None) for pair in a["weights"])]
        assert a["flip"]==b["flip"]
        for name in ("gradients","before","after","dot","cosine"):
            check(name,a[name],b[name])
        for k,grad in enumerate(a["gradients"]):
            updated=[x-.01*g for x,g in zip(lab.params(net),grad,strict=True)]
            check("updated",updated,b["updated"][k])
        check("archived_cosine",old["cosines"][j],b["cosine"])
    traces=lab.check_record(net,spec,RECORD/"updates.json")
    pipeline=read(RECORD/"pipeline.json")
    assert pipeline["plan_sha256"]==digest(RECORD/"cross_plan.json")
    assert read(RECORD/"cross_plan.json")==dict(net,masks={"all":lab.unpack("11111111"),"cross":lab.unpack("01011101")})
    cross=[]
    for row in pipeline["runs"]:
        item=results[int(spec["masks"][row["mask"]],2)]
        k=0 if row["objective"]=="token_mean" else 1
        factor=item["active"] if row["objective"]=="sum_micro_means" else 1
        gradient=lab.flat([stage["gradient"] for stage in row["stages"]])
        cross.extend(abs(x-y*factor) for x,y in zip(gradient,item["gradients"][k],strict=True))
        assert abs(row["logged_mean"]-item["before"][k])<2e-14
    assert len(cross)==144 and max(cross)<2e-14
    return dict(module=digest(MODULE),plan=digest(lab.PLAN),source=digest(LAB/"step_math.py"),
                output=digest(RECORD/"updates.json"),prior=digest(ROOT/"research/reading/microbatch-angle-20261211.json"),
                states=256,summary=lab.sweep(net,spec),invalid=11,torch=traces,
                browser_vs_pipeline=dict(components=len(cross),max_diff=max(cross)),
                checks={k:dict(n=len(v),max_diff=max(v)) for k,v in errors.items()})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    report=calculate()
    write(Path(__file__).with_suffix(".json"),report)
    print(report["checks"],report["torch"])
