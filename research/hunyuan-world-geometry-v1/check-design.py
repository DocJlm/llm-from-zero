from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
def read(name):return json.loads((D/name).read_text('utf8'))
c=read('experiment-contract.json');g=read('scene-contract-results.json');s=read('component-results.json')
assert g['passed'] and g['layout_pairs']==40 and g['worlds']==80 and g['analytic_view_renders']==160 and g['collision_queries']==5120
assert g['minimum_C1_shelf_fraction']>=.01
assert s['passed'] and s['groups']==21 and s['actual_random_attention_forwards']==1 and s['actual_RoPE_forwards']==6
assert c['data']['cpu']['pairs']=={'train':128,'validation':32,'test':40,'OOD':64}
assert c['budgets']['cpu']['steps']*len(c['models'])*len(c['training_seeds'])==36000
assert c['budgets']['gpu_scaled']['steps']*len(c['models'])*len(c['training_seeds'])==180000
for tier in ['cpu','gpu_equivalent','gpu_scaled']:
    for n in c['distributed']['world_sizes']:assert c['budgets'][tier]['global_worlds']%(2*n)==0
assert g['camera_K']==c['intrinsics'] and c['scoring']['collision_segments']==64
text=(D/'experiment-design.md').read_text('utf8')
for phrase in ['单图阶段','BCE','Wilson','2000次','5120','96×64','完整协议设计','待实现命令接口','L∞','像素分别计RGB误差1']:
    assert phrase in text,phrase
assert text.count('\n## ')==11
result={'passed':True,'document_sections':11,'models':3,'training_seeds':3,'budget_arithmetic_consistent':True,
 'CPU_design_updates_total':36000,'GPU_scaled_design_updates_total':180000,'global_batch_pair_divisibility_checked':True,
 'analytic_preflight_passed':True,'source_component_checks_passed':True,'complete_learning_implementation':False,
 'not_a_quality_acceptance':True,'files':[{'name':name,'sha256':hashlib.sha256((D/name).read_bytes()).hexdigest()} for name in ['experiment-design.md','experiment-contract.json','check-scene-contract.py']]}
with (D/'design-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result))
