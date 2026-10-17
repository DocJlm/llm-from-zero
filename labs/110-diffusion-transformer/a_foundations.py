"""Original finite arithmetic for DiT teaching; no model, dataset, network, or GPU."""
from pathlib import Path
from fractions import Fraction as F
from datetime import datetime, timezone
import hashlib
import json
import math
import platform

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent / 'results/a-foundations-v1.json'
assert not OUT.exists(), 'Preserve the original run receipt'
OUT.parent.mkdir(parents=True, exist_ok=True)
report = {'scope': 'original finite arithmetic; no training or generated image metrics',
          'started_at': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
          'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'checks': [], 'model_runs': 0, 'network_calls': 0, 'gpu_used': False}

def record(name, result):
    report['checks'].append({'name': name, 'passed': True, 'result': result})

try:
    x = [[[c * 100 + y * 4 + z for z in range(4)] for y in range(4)] for c in range(2)]
    patches = [[x[c][r + u][s + v] for c in range(2) for u in range(2) for v in range(2)]
               for r in (0, 2) for s in (0, 2)]
    assert patches[0] == [0, 1, 4, 5, 100, 101, 104, 105]
    assert patches[3] == [10, 11, 14, 15, 110, 111, 114, 115]
    restored = [[[None] * 4 for _ in range(4)] for _ in range(2)]
    for k, a in enumerate(patches):
        r, s = 2 * (k // 2), 2 * (k % 2)
        for c in range(2):
            for u in range(2):
                for v in range(2):
                    restored[c][r+u][s+v] = a[4*c+2*u+v]
    assert restored == x
    output_order = [x[c][u][v] for u in range(2) for v in range(2) for c in range(2)]
    assert output_order == [0, 100, 1, 101, 4, 104, 5, 105]
    assert output_order != patches[0]
    record('patch_channel_order_and_inverse', {'input': x, 'patches_cuv': patches,
                                              'first_output_patch_uvc': output_order,
                                              'raw_inverse_equal': True})

    def projection(a):
        m0, m1 = sum(a[:4])/F(4), sum(a[4:])/F(4)
        contrast = (a[2]+a[3]-a[0]-a[1])/F(2)
        return [m0, m1, contrast, m1-m0]
    changed = [1, 0, 3, 6, 100, 101, 104, 105]
    assert changed != patches[0]
    assert projection(changed) == projection(patches[0]) == [F(5,2),F(205,2),F(4),F(100)]
    record('linear_projection_is_not_raw_rearrangement',
           {'collision_patch': changed, 'both_outputs': list(map(str, projection(changed)))})

    shapes = []
    for latent_size in (32, 64):
        for patch in (2, 4, 8):
            t = (latent_size // patch)**2
            assert t*patch*patch*4 == latent_size*latent_size*4
            shapes.append({'latent_size':latent_size,'patch':patch,'tokens':t,
                           'raw_features':patch*patch*4,'head_features':patch*patch*8})
    assert shapes[0]['tokens'] == 256 and shapes[3]['tokens'] == 1024
    record('six_latent_shapes', shapes)

    def macs(t, d): return 12*t*d*d + 2*t*t*d
    small, large = macs(4,8), macs(16,8)
    assert (small,large) == (3328,16384)
    assert F(large,small) == F(64,13)
    record('principal_block_macs_not_wall_time',
           {'T4_d8':small,'T16_d8':large,'ratio':str(F(large,small)),
            'attention_matrix_element_ratio':16,
            'convention':'one multiply-accumulate=one MAC; FLOPs approximately twice MACs; omitted terms listed in chapter'})

    # y=w*(x+g*a*x), L=(y-target)^2/2, simultaneous SGD updates, exact fractions.
    w,g,a,x0,target,lr=F(0),F(0),F(3),F(2),F(1),F(1,10)
    trace=[]
    for step in range(3):
        h=x0+g*a*x0
        y=w*h
        delta=y-target
        dw,dg,da=delta*h,delta*w*a*x0,delta*w*g*x0
        trace.append({'step':step,'w':str(w),'g':str(g),'a':str(a),'y':str(y),
                      'dw':str(dw),'dg':str(dg),'da':str(da)})
        if step==0: assert (dw,dg,da)==(F(-2),F(0),F(0))
        if step==1: assert (dw,dg,da)==(F(-6,5),F(-18,25),F(0))
        if step==2: assert da != 0 and g == F(9,125)
        w,g,a=w-lr*dw,g-lr*dg,a-lr*da
    record('zero_head_then_gate_then_branch_gradient',
           {'scope':'scalar chain-rule illustration, not a DiT training run','trace':trace})

    cond=[1,2,3,4,.1,.2,.3,.4]
    null=[.5,1,1.5,2,-.1,-.2,-.3,-.4]
    guided3=[null[i]+3*(cond[i]-null[i]) if i<3 else cond[i] for i in range(8)]
    guided4=[null[i]+3*(cond[i]-null[i]) if i<4 else cond[i] for i in range(8)]
    assert guided3==[2,4,6,4,.1,.2,.3,.4]
    assert guided4==[2,4,6,8,.1,.2,.3,.4]
    record('guidance_channels_and_untouched_variance',{'cond':cond,'null':null,'scale':3,
                                                      'guided3':guided3,'guided4':guided4})

    def variance(v):
        f=(v+1)/2
        return math.exp(f*math.log(.1)+(1-f)*math.log(.01))
    assert math.isclose(variance(0),math.sqrt(.001),rel_tol=1e-14)
    assert math.isclose(variance(3),1,rel_tol=1e-14) and variance(3)>.1
    record('learned_range_zero_and_unclamped_extrapolation',
           {'min':.01,'max':.1,'v0_variance':variance(0),'v3_variance':variance(3)})

    budget=small*100
    updates=budget//large
    assert updates==20 and updates*large<=budget<(updates+1)*large
    record('fixed_updates_differ_from_fixed_compute',
           {'small_updates':100,'large_updates_under_equal_principal_macs':updates,
            'budget_macs':budget,'unused_macs':budget-updates*large,
            'scope':'illustrative one-block forward budget; no measured throughput'})
    report['passed']=True
except Exception as exc:
    report['passed']=False
    report['error']=repr(exc)
finally:
    report['finished_at']=datetime.now(timezone.utc).isoformat()
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':len(report['checks']),
                  'path':OUT.relative_to(ROOT).as_posix()},ensure_ascii=False))
if not report['passed']: raise SystemExit(1)
