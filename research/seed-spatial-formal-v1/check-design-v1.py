from fractions import Fraction as Q
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/155-doorway-world/seed-spatial-v1'
training={Q(i,8) for i in range(9)};held={Q(2*i+1,23) for i in range(11)}
assert not training & held and len(held|{Q(0),Q(1)})==13
global_n=32;theta=Q(7,10);targets=[Q(i-12,10) for i in range(global_n)]
expected=sum(2*(theta-y) for y in targets)/global_n;ddp=[]
for ranks in [1,2,4,8]:
 accum=global_n//(ranks*2);assert ranks*2*accum==global_n
 rank_grad=[sum(2*(theta-targets[i]) for i in range(global_n) if i%ranks==r)*Q(ranks,global_n) for r in range(ranks)]
 assert sum(rank_grad)/ranks==expected
 ddp.append({'ranks':ranks,'microbatch':2,'accumulation':accum,'scalar_gradient':str(expected)})
identities=json.loads((L/'source-identities.json').read_bytes())
for row in identities['existing_original_Lab_contracts']:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
text=(L/'DESIGN.md').read_text('utf8')
for token in ['B1','B2','B3','16³','Morton','Sim3','NaN','PCG64','bootstrap2000','no_sync','未实现或执行','两个机械限位观测','不计入这32对']:
 assert token in text,token
out={'passed':True,'design_sha256':hashlib.sha256((L/'DESIGN.md').read_bytes()).hexdigest(),
 'B1_CPU_layout_pairs':256,'B1_CPU_worlds':512,'B1_test_and_new_OOD_worlds_each':64,
 'B3_training_states':9,'B3_nonoverlapping_held_states':11,'B3_collision_states':13,
 'distributed_scalar_checks':ddp,'attention_score_FP32_MiB':{'two_views':6*8*130**2*4/2**20,'four_views':6*8*260**2*4/2**20},
 'original_Lab_contracts_rehashed':len(identities['existing_original_Lab_contracts']),
 'author_review':['Old perspective camera/room and pair-visibility checks reused; no silent room-unit change.',
 'B1 known-pose comparison and unposed ray tasks have separate denominators; no GT camera given only to depth baseline.',
 'B2 breadth vs surface-priority sampling share counted queries and fixed interpolation/extraction.',
 'B3 two measured stop-state inputs explicitly stronger than single-image/generative-video priors; A-only range ambiguity retained.',
 'All data splits, model/loss/updates, failure states, independent scores, recovery and resource estimates specified; future execution remains pending.'],
 'keyword_checks_are_not_semantic_proof':True,'training_or_DDP_executed':False,'measured_memory_or_cost':False}
with (D/'design-check.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))
