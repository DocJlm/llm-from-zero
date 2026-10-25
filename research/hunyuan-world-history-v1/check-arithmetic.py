"""Original explanatory counterexamples; no upstream model or measured benchmark."""
from pathlib import Path
from itertools import product
import json, math

D = Path(__file__).resolve().parent
rows = []

def record(name, values, boundary):
    rows.append({'name': name, 'passed': True, 'values': values, 'boundary': boundary})

# The panorama seam joins the first and last columns; padding is not new evidence.
width, pad = 8, 2
indices = [(i-pad) % width for i in range(width+2*pad)]
assert indices == [6,7,0,1,2,3,4,5,6,7,0,1]
assert indices[1:4] == [7,0,1]
record('circular_panorama_coordinate_remap', {'padded_to_original': indices, 'seam_object': indices[1:4]},
       'Illustrative pixel-index mapping, not the published detector or box deduplication implementation.')

directions = [(math.cos(k*math.pi/3), math.sin(k*math.pi/3), 0) for k in range(6)]
centres = [(0,0,0)] * 6
assert len(set(centres)) == 1 and len(directions) == 6
record('six_views_one_observation_centre', {'views':6, 'centres':len(set(centres))},
       'Changing direction alone does not reveal translation-dependent occlusion.')

# Identical input cannot determine an independent hidden branch.
truth = [0,1]
prediction = [.5,.5]
brier = sum((p-y)**2 for p,y in zip(prediction,truth))/2
bce = -sum(y*math.log(p)+(1-y)*math.log(1-p) for p,y in zip(prediction,truth))/2
assert brier == .25 and math.isclose(bce, math.log(2))
record('hidden_branch_information_limit', {'Brier':brier,'BCE':bce},
       'Analytic balanced-pair example, not a trained model or empirical success rate.')

switches = list(product([0,1], repeat=3))
assert len(switches)==8 and sum(sum(s) for s in switches)/8==1.5
record('independent_prior_dropout', {'combinations':switches,'each_probability':.125,'expected_active':1.5},
       'Assumes the independent 0.5 switches stated in the appendix; not measured training frequencies.')

patches = 2*3
assert patches+2 == 8 and 2*patches+2 == 14
record('additive_depth_not_extra_sequence', {'simplified_tokens':8,'incorrect_concatenation_tokens':14},
       'Counts only the paper prompt expression; excludes unspecified backbone special tokens.')

oriented = [1-dot for dot in [1,-1]]
unoriented = [1-abs(dot) for dot in [1,-1]]
assert unoriented==[0,0] and oriented==[0,2]
record('normal_sign_counterexample', {'absolute_dot_loss':unoriented,'oriented_loss':oriented},
       'Both vectors are unit length; absolute-dot loss alone cannot recover outward orientation.')

e, alpha = 4., 2.
q_star = alpha/e
loss = lambda q:q*e-alpha*math.log(q)
assert loss(q_star)<loss(.25) and loss(q_star)<loss(1) and loss(1e-9)>loss(q_star)
record('positive_error_weight_optimum', {'positive_error':e,'alpha':alpha,'q_star':q_star,'loss':loss(q_star)},
       'For e>0, optimum is alpha/e; no finite optimum is asserted when e=0. This is a scalar explanation.')

# Masked accuracy does not say anything about excluded pixels.
errors = [0,0,10,10]
mask = [1,1,0,0]
masked = sum(e*m for e,m in zip(errors,mask))/sum(mask)
assert masked == 0 and sum(errors)/4 == 5
record('visibility_mask_counterexample', {'masked_error':masked,'all_pixel_error':5,'coverage':.5},
       'Synthetic errors illustrate coverage dependence, not WorldMirror output.')

reductions = {'DTU_pi3_1.198_to_1.017':(1.198-1.017)/1.198*100,
              'NRGBD_0.041_to_0.016':(.041-.016)/.041*100}
assert math.isclose(reductions['DTU_pi3_1.198_to_1.017'],15.1085141903172)
assert math.isclose(reductions['NRGBD_0.041_to_0.016'],60.97560975609756)
record('table_relative_reductions', reductions,
       'Computes (old-new)/old from displayed rounded table values; does not invent an explanation for prose differences.')

assert 25.98>25.77 and .214>.208
record('post_optimization_metric_tradeoff', {'PSNR':[25.77,25.98],'LPIPS':[.208,.214]},
       'WorldMirror table8 author values: larger PSNR helps, larger LPIPS hurts. No new model measurement.')

generated = {100,101,102,103}
contexts = [{7,8,9,10},{8,9,10,100},{9,10,100,101},{10,100,101,102}]
union = set().union(*contexts)
external = union-generated
assert external == {7,8,9,10} and union & generated == {100,101,102}
assert not external & generated
record('teacher_context_union_removes_targets', {'raw_union':sorted(union),'teacher_external':sorted(external)},
       'Original set example, not a reproduction of the PRoPE or distillation network.')

old_indices = [10,97,98,99]
reframed = [0,1,2,3]
assert old_indices[-1]-old_indices[0]==89 and reframed[-1]-reframed[0]==3
record('reframing_indices_not_physical_pose', {'old_ids':old_indices,'illustrative_model_indices':reframed},
       'Simplified renumbering only; not the paper exact RoPE layout or an attention decay guarantee.')

bank_sizes = [10,100,1000]
selected = [min(4,n) for n in bank_sizes]
assert selected==[4,4,4] and bank_sizes[-1]>bank_sizes[0]
record('fixed_context_growing_history', {'bank_sizes':bank_sizes,'selected':selected},
       'Illustrates input-size versus stored-history distinction; no claim about exact index complexity.')

counts = {'Sekai':40000,'DL3DV_render':60000,'UE':50000,'games':170000}
total = sum(counts.values())
ratios = {k:v/total*100 for k,v in counts.items()}
assert total==320000 and list(ratios.values())==[12.5,18.75,15.625,53.125]
record('reported_dataset_composition', {'counts':counts,'total':total,'percent':ratios},
       'Author dataset table arithmetic, not per-step sampling proportions or a locally downloaded dataset.')

nfe_ratio = 100/4
frame_interval_ms = 1000/24
assert nfe_ratio==25 and math.isclose(frame_interval_ms,41.666666666666664)
record('nfe_and_output_cadence', {'NFE_ratio':nfe_ratio,'frame_interval_ms':frame_interval_ms},
       'Neither ratio determines end-to-end speedup, input response, first-frame latency, memory, or cost.')

target = [0.,0.,0.]
outward = [1.,1.,1.]
returning = outward.copy()
mse = lambda a,b:sum((x-y)**2 for x,y in zip(a,b))/len(a)
assert mse(outward,returning)==0 and mse(target,returning)==1
record('consistent_but_wrong_cycle', {'cycle_MSE':0,'independent_truth_MSE':1},
       'Synthetic sequence shows self-consistency is not independent truth accuracy; not a video benchmark.')

assert 19.31>18.94 and .383>.371
assert .031>.024 and .031>.029
record('play_reported_metric_tradeoffs', {'teacher_distilled_PSNR':[19.31,18.94],
       'teacher_distilled_LPIPS':[.383,.371],'short_rotation':[.031,.024,.029]},
       'Retains direction and comparison setting of author values; no universal superiority assertion.')

assert math.isclose(48.1+51.9,100) and 48.1<50
record('human_preference_not_universal_win', {'distilled':48.1,'bidirectional':51.9},
       'Reported preference shares; no significance test without per-comparison allocation and dependence structure.')

result = {'passed':True,'groups':len(rows),'checks':rows,
          'neural_forwards':0,'autograd_calls':0,'optimizer_updates':0,
          'benchmark_measurements':0,'GPU_runs':0,'source_code_execution':0}
with (D/'arithmetic-results.json').open('x',encoding='utf8') as f:
    json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(rows),'neural_forwards':0,'updates':0}))
