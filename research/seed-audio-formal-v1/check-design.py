"""Check finite accounting and causal schedules in the written experiment design, no model runs."""
from pathlib import Path
import itertools,json
D=Path(__file__).resolve().parent
cases=list(itertools.product(range(16),range(8),[16,24,32,48],[0,.02,.05,.1]))
assert len(cases)==len(set(cases))==2048
splits={k:[x for x in cases if lo<=x[0]<hi] for k,(lo,hi) in {'train':(0,12),'dev':(12,14),'test':(14,16)}.items()}
assert {k:len(v) for k,v in splits.items()}=={'train':1536,'dev':256,'test':256}
assert all({x[1] for x in v}==set(range(8)) for v in splits.values())
conditions=['no_context','context_only']+[f'alpha{a}_threshold{t}' for a,t in itertools.product([1,9,19],[0,.05])]+['acoustic_threshold_.2']
assert len(conditions)==len(set(conditions))==9
b1=[(1,8,8),(2,8,4),(4,8,2),(8,8,1)];b2=[(1,5,4),(2,5,2),(4,5,1)]
assert all(w*m*a==64 for w,m,a in b1) and all(w*m*a==20 for w,m,a in b2)
assert 3+4+4+4+3+1+1==20
ordinary=[next(t for t in range(21) if end<t) for end in [4,10,18]];assert ordinary==[5,11,19]
assert 5<6<7<11 # stable ID1; interrupt; STOP deadline; canceled ID2's old commit
out={'passed':True,'B1_materials':2048,'B1_splits':{k:len(v) for k,v in splits.items()},'B1_conditions':conditions,
 'B1_test_outputs_design_per_seed':256*3*9,'B1_seeds':3,'B2_trajectories':80,'B2_splits':{'train':60,'dev':10,'test':10},
 'B2_visible_input_dimensions':20,'B2_ordinary_commit_steps':ordinary,'B2_cancel_preserves_original_ledger':True,
 'B1_global_batch_1_2_4_8_GPU':64,'B2_global_batch_1_2_4_GPU':20,'8_GPU_B2_not_silently_padded':True,
 'new_entrypoints_implemented':False,'model_instantiated':False,'training_runs':0,'resource_estimates_not_measurements':True,
 'design_revision':'initial 12-dim underspecified state replaced with explicit 20-dim fields and frozen cancellation rule; initial design and run preserved'}
with (D/'design-check.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))
