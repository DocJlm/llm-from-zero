"""Feed known templates and invalid outputs to the same slot scorer used for generation."""
import argparse
from pathlib import Path

import numpy as np

from b_conditional_sample import Experiment, score
from b_first_train import job_table, save_json, setup


def run(diffusion, first_stage):
    setup(101)
    exp=Experiment(job_table()["S-AE-101-n16-s1-r11"],diffusion,first_stage)
    def case(condition, rows):
        return exp.condition_metrics(condition,[dict(r,slot=128*condition+i) for i,r in enumerate(rows)])
    def template(lib_index, condition):
        model_image=(exp.library[lib_index].transpose(2,0,1)*2-1).astype(np.float32)
        return score(model_image,0,exp.conditions[condition],exp.refs,exp.library,exp.radius)
    result={}
    for group,key in ((0,"held_out_uniform"),(1,"seen_balanced")):
        targets=[r["library_row"] for r in exp.refs if r["condition_id"]==exp.conditions[group] and r["split"] in ("train","combination_holdout")]
        data=[template(i,group) for i in targets]
        result[key]=case(group,[data[i%len(data)] for i in range(128)])
        assert result[key]["matched"]==128 and result[key]["coverage"]==len(data) and result[key]["passed"]
    assert result["held_out_uniform"]["tv"]==0 and abs(result["seen_balanced"]["tv"]-1/48)<1e-12
    repeated=case(0,[template(0,0)]*128)
    assert repeated["accepted"]==repeated["matched"]==128 and repeated["coverage"]==1 and repeated["tv"]==15/16 and not repeated["passed"]
    wrong=case(1,[template(0,1)]*128)
    assert wrong["accepted"]==128 and wrong["matched"]==0 and wrong["tv"]==1
    dev=next(r["library_row"] for r in exp.refs if r["condition_id"]==exp.conditions[1] and r["split"]=="dev")
    outside=case(1,[template(dev,1)]*128)
    assert outside["matched"]==128 and outside["legal_coverage"]==1 and outside["coverage"]==0 and outside["tv"]==1
    partial=case(0,[template(0,0)]*64)
    assert partial["content_match_rate"]==1 and partial["delivery_match_rate"]==.5 and partial["completed"]==64 and not partial["passed"]
    invalid=[]
    for value,expected in ((np.nan,"nonfinite"),(1.01,"outside_range")):
        row=score(np.full((3,32,32),value,dtype=np.float32),0,exp.conditions[0],exp.refs,exp.library,exp.radius)
        assert row["error"]==expected and row["completed"] and not row["bounded"] and row["nearest"] is None
        invalid.append(row)
    result.update(collapsed=repeated,wrong_condition=wrong,valid_dev_variant_outside_target=outside,half_delivered=partial,
                  invalid_rows=invalid,source="original templates and deliberately invalid test arrays",denoiser_calls=0)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("diffusion","first-stage","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    result=run(a.diffusion,a.first_stage)
    save_json(a.out,result)
    print([(k,result[k]["tv"]) for k in ("held_out_uniform","seen_balanced","collapsed","wrong_condition","valid_dev_variant_outside_target")])
