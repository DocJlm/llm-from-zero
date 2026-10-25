from pathlib import Path
import json,math,statistics
D=Path(__file__).resolve().parent
rows=[]
def record(name,values,boundary):rows.append({'name':name,'passed':True,'values':values,'boundary':boundary})

normalise=lambda a:[(x-min(a))/(max(a)-min(a)) for x in a]
assert normalise([2,4,6])==normalise([20,40,60])==[0,.5,1]
record('normalised_depth_loses_absolute_scale',{'first':[2,4,6],'second':[20,40,60],'both':[0,.5,1]},
       'Original min-max example, not a claim about the exact upstream preprocessing solver.')

noisy,none=2.691,.982
assert noisy>none
record('bad_intrinsics_can_be_worse_than_none',{'noisy_DT U_acc'.replace(' ',''):noisy,'no_prior_DTU_acc':none,'ratio':noisy/none},
       'Mirror v2 table12, 0.6x intrinsics versus same-table baseline; not table1 or a universal noise threshold.')

p0=[.068,1.356,.015,.698];p5=[.044,.982,.018,.735]
assert p5[0]<p0[0] and p5[1]<p0[1] and p5[2]>p0[2] and p5[3]>p0[3]
record('prior_dropout_tradeoff',{'always_on':p0,'drop_half':p5},'Mirror v2 table14, lower is better in all four columns.')

overhead=(1.74-1.14)/1.14*100
assert math.isclose(overhead,52.63157894736843)
record('concat_vs_add_measured_FLOPs',{'TFLOPs':[1.14,1.74],'increase_percent':overhead},
       'Mirror v2 single-image table15. Not total-memory growth, exact quadratic scaling, or local measurement.')

ratios=[f/g-1 for f,g in zip([278.9,1196.2,8134.9],[218.3,963.4,7192.2])]
assert math.isclose(ratios[2]*100,13.10725285726203) and ratios[0]!=ratios[2]
record('task_latency_overhead_depends_on_views',{'views':[4,16,64],'percent':[x*100 for x in ratios]},
       'Mirror v2 table19 uniform single H20 protocol; table8 <2s is not substituted as denominator.')

assert 42+28==70 and 32*70==2240
record('wall_clock_and_GPU_hours',{'wall_clock_hours':70,'nominal_GPU_hours':2240},
       'Arithmetic on author-reported 32 H20 configuration, not measured utilisation, price, or a training run.')

fps=[2.8,3.8,16.,24.];relative=[x/fps[0] for x in fps]
assert math.isclose(relative[-1],8.571428571428571) and relative[-1]!=100/4
record('engineering_FPS_ratio_separate_from_NFE',{'FPS':fps,'vs_baseline':relative,'NFE_ratio':25},
       'Play v2 table4. Cannot multiply these ratios without a compatible shared benchmark denominator.')

def relative_scale(a):
    b=[x-a[0] for x in a];scale=max(abs(x) for x in b)
    if scale==0:raise ValueError('undefined translation scale')
    return [x/scale for x in b]
target=[0,1,2];pred=[10,12,14]
assert relative_scale(target)==relative_scale(pred)==[0,.5,1]
record('normalised_pose_error_hides_step_scale',{'target':target,'predicted':pred,'normalised_squared_error':0},
       'Original 1D counterexample to metric-scale inference from aligned translation. Not a VIPE execution.')
try:relative_scale([1,1,1])
except ValueError:pass
else:raise AssertionError('zero motion denominator')
record('stationary_scale_is_undefined',{'zero_motion_rejected':True},
       'Toy contract explicitly refuses 0/0; the paper does not fully specify this degenerate case.')

scores=[88.76,69.05,66.51,86.43,89.07,85.17,73.16]
assert round(sum(scores)/len(scores),2)==79.74
assert scores[0]<92.98 and scores[2]<71.25 and scores[3]<86.87
record('WorldScore_average_not_all_column_wins',{'seven_columns':scores,'mean':sum(scores)/7},
       'Play v2 table9 visual rows verified; printed rounded arithmetic, not a benchmark rerun.')

motion=[1,1,1,6];pmr=max(motion)/statistics.median(motion)
assert pmr==6 and pmr>5
record('motion_peak_to_median_threshold',{'motions':motion,'PMR':pmr,'threshold':5},
       'Original filtering example; no evidence that every rejected clip is erroneous. Zero median needs explicit handling.')

assert (16-1)*4+1==61 and (160-1)*4+1==637
record('causal_first_frame_shape_compatibility',{'latents':[16,160],'frames':[61,637]},
       'The two reported shapes fit this relation. Arithmetic compatibility alone does not verify a VAE implementation.')

result={'passed':True,'groups':len(rows),'checks':rows,'neural_forwards':0,'autograd_calls':0,'optimizer_updates':0,
        'benchmark_runs':0,'GPU_runs':0,'upstream_code_execution':0}
with (D/'adoption-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(rows),'neural_forwards':0,'updates':0}))
