from pathlib import Path
from collections import Counter
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';PARENT='929e6adde335baf80927f190f5c52afd2dd1942d'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==PARENT
for name in ['core-v1','recovery-v1','evaluation-v1','plan-v2','audit-plan-v1','package-v1','preservation-v1']+[f'candidates-{s}-v1' for s in ['train','validation','test','ood']]:assert read(D/(name+'.status.json'))['exit_code']==0
for item in read(D/'run-plan.json'):assert read(D/(item['label']+'.status.json'))['exit_code']==0
for name in ['core-checks','corpus-checks','recovery-checks','evaluation-checks','audit-plan-checks','package-checks','preservation-check']:assert read(D/(name+'.json'))['passed']
calls=Counter()
parts={'local_provider_generation':read(D/'corpus-checks.json')['candidate_model_calls'],'mechanism_fusion':read(D/'core-checks.json')['actual_fusion_calls'],
       'repeated_fusion_training':read(D/'recovery-checks.json')['training_model_calls'],'local_fusion_evaluation':read(D/'evaluation-checks.json')['new_fusion_calls'],
       'outside_provider_generation':read(D/'package-checks.json')['provider_calls'],'outside_fusion':read(D/'package-checks.json')['fusion_calls']}
for value in parts.values():calls.update(value)
save(D/'execution-summary.json',{'actual_neural_call_groups':parts,'actual_neural_calls_total':dict(calls),'updates_actual_repeated':24,'neural_backward_calls':48,
     'local_provider_rows':160,'outside_provider_rows':64,'new_provider_generation_during_local_comparison':0,'completed_provider_reopen_new_rows':0,
     'scope':'attributable cached provider costs in comparison tables are not added again as new work','full_training':False,'PTQ_implemented':False,'GPU_runs':0})
block='''> **最新续作定位（Lab156四候选融合核心）**：2026-10-25，Goal active，父929e6add。四个冻结提供者、合同规则选择、独立F模型、CPU诊断恢复/项目外全链路及F三seed计划已实现。见FUSION_GUIDE/AMENDMENTS_04、reading/reservation-translation-fusion-v1.md和reservation-translation-fusion-acceptance-v1.json。

> **实际检查**：19机制/11审计计划通过；F12与5+7全状态同，342张量叶，24重复更新/48反向。共同初始化同SFT，额外237568位置参数，总1247232；输入最长531/536、上限2048，词表不扩。四比较均0/16、验证0/8，不声称收益；删否定扰动0/40、改数字1/40实际改变。20成员包外新生成64提供者行、16候选/F响应一致，复开0新生成、改ID另16F内容同。

> **直接下一与边界**：按reservation-translation-fusion-v1/adoption-next.md做教学PTQ真实打包/回读/开销与误差，并将F/PTQ推理接可恢复队列，再四候选/实验正式页和交互。F完整计划v2锁源码/数据，3seed各1000步、33命令未执行；F批量推理仍一次性，PTQ未实现。旧Lab315文件保持/2说明有快照，262源锁/4263个Lab155文件/4候选/设计保持；候选生产原源码映射留证。正式361+7不变，0新外部源/全文/Datawhale信用/上游权重/安装/模型API/GPU/代理/云费/听核/浏览器。全家族17方向/逐篇/最终公开验收继续，私有备份，未公开/complete。

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in maintenance:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel
for rel in maintenance[:2]:
    p=R/rel;raw=p.read_bytes();i=raw.index(b'\n')+1;p.write_bytes(raw[:i]+b'\n'+block.encode('utf8')+raw[i:])
p=R/maintenance[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab156四候选融合核心\n\n'+block.replace('> ','').rstrip()+'\n').encode('utf8'))
p=R/maintenance[3];raw=p.read_bytes().decode('utf8');document=json.loads(raw)
family=next(f for f in document['families'] if f['family']=='混元 Hunyuan');old_family=copy.deepcopy(family)
items=[v for v in family.values() if isinstance(v,list) and any(isinstance(e,dict) and e.get('name')=='翻译与专用模型' for e in v)];assert len(items)==1
entry=next(e for e in items[0] if isinstance(e,dict) and e.get('name')=='翻译与专用模型');old_entry=copy.deepcopy(entry)
next_text='按reservation-translation-fusion-v1/adoption-next.md直接做Lab156教学PTQ真实打包回读及F/PTQ可恢复队列，再四候选与实验正式整合。'
entry['state']='original_lab_fusion_core_done_PTQ_and_fusion_queue_pending';entry['next']=next_text
fusion={'reading':'reading/reservation-translation-fusion-v1.md','manifest':'manifests/reservation-translation-fusion-v1.json','acceptance':'reservation-translation-fusion-acceptance-v1.json',
        'mechanism_checks':19,'audit_plan_checks':11,'12_vs_5_plus_7_equal':True,'tensor_leaves':342,'updates_actual_repeated':24,'neural_backward_calls':48,
        'common_initialization_matches_SFT':True,'parameters':1247232,'additional_position_parameters':237568,'input_limit':2048,'vocabulary_extended':False,
        'local_provider_rows':160,'four_comparison_joint_each':0,'validation_joint':0,'effective_drop_negation_changes':0,'effective_number_changes':1,
        'outside_package_members':20,'outside_new_provider_rows':64,'candidate_and_fusion_rows_equal':16,'renamed_fusion_rows_equal':16,
        'full_F_plan_steps_per_seed':1000,'full_F_plan_seeds':[17,29,43],'full_F_plan_executed':False,'fusion_batch_queue':False,'PTQ':False,'formal_integration':False}
entry['original_lab_fusion']=fusion;family['state']='language_multimodal_formal_done_translation_fusion_core_ready_PTQ_pending';family['next']=next_text
family['reading_records'].append('reading/reservation-translation-fusion-v1.md')
start=raw.rfind('{',0,raw.index('翻译与专用模型'));decoded,extent=json.JSONDecoder().raw_decode(raw[start:]);assert decoded==old_entry
end=start+extent-1;prefix=raw[:end];trim=prefix.rstrip();tail=prefix[len(trim):]
lines=json.dumps({'original_lab_fusion':fusion},ensure_ascii=False,indent=2).splitlines()[1:-1]
updated=trim+',\n'+'\n'.join('        '+line for line in lines)+tail+raw[end:]
def replace_value(s,a,b,n):
    a=json.dumps(a,ensure_ascii=False);b=json.dumps(b,ensure_ascii=False);assert s.count(a)==n;return s.replace(a,b)
updated=replace_value(updated,old_entry['state'],entry['state'],1);updated=replace_value(updated,old_family['state'],family['state'],1)
assert old_entry['next']==old_family['next'];updated=replace_value(updated,old_entry['next'],next_text,2)
record='        '+json.dumps('reading/reservation-translation-run-v1.md');assert updated.count(record)==1
updated=updated.replace(record,record+',\n        '+json.dumps('reading/reservation-translation-fusion-v1.md'),1)
assert json.loads(updated)==document;p.write_bytes(updated.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in maintenance],'other_families_unchanged':True,'historical_translation_stages_preserved':True})
old=read(R/'research/manifests/reservation-translation-run-v1.json')
ignored=set(subprocess.check_output(['git','ls-files','--others','--ignored','--exclude-standard','--','labs/156-reservation-translation'],cwd=R).decode('utf8').splitlines())
lab_files=[lock(p) for p in sorted(L.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in ignored]
assert not any(x['path'].endswith('checkpoint.pt') for x in lab_files)
save(R/'research/manifests/reservation-translation-fusion-v1.json',{'version':'reservation-translation-fusion-v1','parent_commit':PARENT,'lab_files':lab_files,
     'source_locks':old['source_locks'],'candidate_locks':old['candidate_locks'],'experiment_design':old['experiment_design'],
     'new_external_sources':0,'new_full_reading_credit':0,'new_Datawhale_credit':0,'preservation':read(D/'preservation-check.json'),'execution':read(D/'execution-summary.json'),
     'package':read(D/'package-checks.json')['archive'],'full_F_plan':lock(L/'plans/fusion-full-v2/plan.json'),'producer_source_mapping':lock(D/'candidate-source-map.json'),
     'formal_content':361,'navigation':7,'new_formal_pages':0,'full_training_executed':False,'PTQ_implemented':False,'fusion_batch_queue_implemented':False,
     'whole_book_complete':False,'public_release':False})
evidence=[lock(p) for p in sorted(D.iterdir()) if p.is_file() and p.suffix in {'.json','.log','.md'} and not p.name.startswith('finish-')]
evidence+=[lock(R/'research/reading/reservation-translation-fusion-v1.md'),lock(R/'research/manifests/reservation-translation-fusion-v1.json')]
save(R/'research/reservation-translation-fusion-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal':'active','parent_commit':PARENT,
     'fusion_core_stage_passed':True,'complete_lab_acceptance':False,'formal_acceptance':False,'fusion':fusion,'preservation':read(D/'preservation-check.json'),
     'formal_content':361,'navigation':7,'new_external_sources':0,'new_full_reading_credit':0,'new_Datawhale_credit':0,'new_upstream_weights':0,'new_dependency_installs':0,
     'model_API_calls':0,'GPU_runs':0,'agents_spawned':0,'public_release':False,'whole_book_complete':False,
     'next':'research/reservation-translation-fusion-v1/adoption-next.md','evidence':evidence})
print(json.dumps({'passed':True,'lab_files':len(lab_files),'lab_bytes':sum(x['bytes'] for x in lab_files),'source_locks':len(old['source_locks']),'goal':'active'}))
