"""Recompute the saved report with independent scalar loops and explicit counts."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

from scalar_oracle import calculate, maximum_error, flatten

HERE=Path(__file__).resolve().parent
SAVED=HERE/'runs/2026-09-20-cpu-v1/report.json'


def verify(path):
    r=json.loads(path.read_text(encoding='utf-8'))
    c=r['config']
    for name,key in [('attention_positions.py','source_sha256'),('config.json','config_sha256')]:
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==r['provenance'][key]
    assert c==json.loads((HERE/'config.json').read_text(encoding='utf-8'))
    out,probs=calculate(r['inputs'],r['weights'],c)
    assert maximum_error(out,r['output'])<2e-14
    assert maximum_error(probs,r['probabilities'])<2e-14
    d,hq,dk,dv=c['width'],c['query_heads'],c['key_width'],c['value_width']
    for row in r['budget']:
        g=row['kv_heads']; b,t=c['batch'],c['length']
        count=(hq*dk*d)+(g*dk*d)+(g*dv*d)+(d*hq*dv)
        assert row['parameters']==count
        assert row['projection_forward_flops']==2*b*t*count
        assert row['full_square_attention_core_flops']==2*b*hq*t*t*(dk+dv)
        assert row['ideal_causal_attention_core_flops']==b*hq*t*(t+1)*(dk+dv)
        assert row['cache_bytes']==b*t*g*(dk+dv)*2
        assert row['compact_cache_elements']==b*t*g*(dk+dv)
    # Independent numerical derivative of one selected output and of sum(output**2).
    h=1e-5
    plus,minus=copy.deepcopy(r['inputs']),copy.deepcopy(r['inputs'])
    plus[0][1][2]+=h;minus[0][1][2]-=h
    yp=calculate(plus,r['weights'],c)[0]
    ym=calculate(minus,r['weights'],c)[0]
    grad=(yp[0][5][1]-ym[0][5][1])/(2*h)
    total_grad=(math.fsum(v*v for v in flatten(yp))-math.fsum(v*v for v in flatten(ym)))/(2*h)
    assert abs(grad-r['numerical_gradient']['analytic'])<2e-9
    assert abs(total_grad-r['input_gradient'][0][1][2])<2e-9
    shifted=calculate(r['inputs'],r['weights'],c,offset=11)[0]
    assert maximum_error(shifted,out)<2e-14
    assert r['averaging_counterexample']['averaged_outputs']==[.5,.5]
    assert abs(r['averaging_counterexample']['original_outputs'][0]-1/(1+math.exp(-2)))<1e-14
    assert r['comparisons']['reset_position_error']>.01
    assert r['comparisons']['double_rotation_error']>.01
    # Comparison error values are main-program outputs, not re-proven by the scalar oracle.
    # check_examples.py separately re-executes full/chunked/cache behaviour.
    return dict(report=str(path.resolve()),scalar_output_max_error=maximum_error(out,r['output']),
                scalar_probability_max_error=maximum_error(probs,r['probabilities']),
                independent_output_gradient=grad,independent_total_gradient=total_grad,
                scope='Saved raw tensors/weights, forward/probabilities, budgets and two scalar gradients; separate behaviour checks cover cache modes.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path,nargs='?',default=SAVED)
    args=p.parse_args()
    print(json.dumps(verify(args.report),ensure_ascii=False,indent=2))
