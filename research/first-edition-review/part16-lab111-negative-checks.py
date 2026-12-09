"""Counterexamples on copied arrays only. No new registered samples."""
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]/"labs/111-flow-matching"
sys.path.insert(0,str(LAB))
import b_integrate as solve
import b_metrics as metrics


def main():
    m8=json.loads((LAB/"b-inputs-v1.json").read_bytes())["distributions"][1]
    other=metrics.target_sample(m8,"dev","bridge")
    bad=other.copy()
    bad[0,0]=np.nan
    records={}
    for name,x in (("missing_last",other[:-1]),("nan_first",bad),("self_comparison",other)):
        r=metrics.measure(m8,"linear","bridge",x,other)
        keys=("planned","produced","finite","missing","nonfinite","sliced_w2_squared","mmd2_unbiased","status","reason")
        records[name]={k:v for k,v in r.items() if k in keys}
        if name=="self_comparison":
            assert r["sliced_w2_squared"]==0 and r["mmd2_unbiased"]<0
        else:
            assert r["finite"]==1023 and r["missing"]+r["nonfinite"]==1
            assert r["mmd2_unbiased"] is None and r["sliced_w2_squared"] is None
    # Invalid interval requests must be rejected before calls, never clipped.
    records["grid_rejections"]=[]
    for args in ((-.01,1.,8),(0.,1.01,8),(.98,.02,8),(.02,.98,0)):
        try:
            solve.grid(*args,"rk4_3_8")
        except ValueError:
            records["grid_rejections"].append(args)
    assert len(records["grid_rejections"])==4
    result=dict(scope="Perturbed independent bridge reference sample, not ordinary quality measurements. "
                      "The self-comparison deliberately violates independence. No optimizer updates.",cases=records)
    (HERE/"part16-lab111-negative-checks.json").write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(records)


if __name__=="__main__":
    main()
