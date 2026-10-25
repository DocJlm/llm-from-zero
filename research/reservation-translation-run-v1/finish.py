from pathlib import Path
from collections import Counter
import copy,datetime,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';PARENT='e6c4ba3e570abe684f1a08196bcaee1674e06573'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==PARENT
for name in ['plan-v1','validation-v1','recovery-v1','report-v1','queue-v2','package-v1','seed-report-v1','preservation-v1']:assert read(D/(name+'.status.json'))['exit_code']==0
assert read(D/'queue-v1.status.json')['exit_code']==1
for item in read(D/'recovery-plan.json'):assert read(D/(item['label']+'.status.json'))['exit_code']==0
for name in ['validation-checks','recovery-checks','report-checks','queue-checks-v2','package-checks','preservation-check']:assert read(D/(name+'.json'))['passed']
old_calls=Counter();old_rows=0
for name in ['continuous','resumed','crashed']:
    for p in (L/'runs/queue-v1'/name/'shards').glob('*.json'):
        payload=read(p)['payload'];old_calls.update(payload['calls']);old_rows+=payload['rows']
save(D/'execution-summary.json',{'training':read(D/'recovery-checks.json'),'validation_checks_model_calls':read(D/'validation-checks.json')['actual_model_calls'],
 'queue_v2_committed_calls':read(D/'queue-checks-v2.json')['observed_committed_calls'],'queue_v2_committed_rows_with_repeats':82,
 'first_failed_attempt_retained_committed_rows':old_rows,'first_failed_attempt_committed_calls':dict(old_calls),
 'outside_queue_committed_calls':read(D/'package-checks.json')['observed_committed_calls'],
 'total_attempted_neural_calls':None,'reason':'killed-process partial batch calls were not captured; committed counts exclude this lost work',
 'full_training_executed':False,'GPU_executed':False,'new_dependency_installs':0,'upstream_weights_downloaded':0,'model_API_calls':0})
block='''> **最新续作定位（Lab156完整运行层与队列）**：2026-10-25，Goal active，父e6c4ba3e。分块验证、CPU完整预算计划、可恢复输入队列、方向/合同/OOD/成对与三seed报告已实现。见RUN_GUIDE/AMENDMENTS_03、reading/reservation-translation-run-v1.md和reservation-translation-run-acceptance-v1.json。

> **实际检查**：15验证计划/17报告/18队列检查通过；新SFT/Don6步与2+4全状态同，各343张量叶，24重复更新/48反向。队列真实强制终止恢复、游标/篡改/重入/编码失败分母通过；11成员包外一批→复制目录→续跑→完成复开，16行同字节，复开0加载/推理。测试8+条件OOD8为0/16，干预0/16对；缺seed29/43，均值null。首轮过早复开被锁拒绝留证，未提交中断计算未知不补编。

> **直接下一与边界**：按reservation-translation-run-v1/adoption-next.md实现F源文+4候选融合、教学PTQ/实际packed开销，再四候选/实验正式页与交互验收。CPU计划teacher2000、SFT/Doff/Don1000、三seed、global32/micro2/eval8/rollout127，仅计划未执行；F/GPU/DDP未实现。旧Lab156有155文件保持、4文件有快照；260旧源+2新部分锁文档/4263个Lab155文件/4候选/设计保持。正式361+7不变。0论文全文/新Datawhale信用/上游权重/安装/模型API/GPU/代理/云费/听核/浏览器。全家族17方向/逐篇/最终公开验收继续，私有备份，未公开/complete。

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in maintenance:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel
for rel in maintenance[:2]:
    p=R/rel;raw=p.read_bytes();i=raw.index(b'\n')+1;p.write_bytes(raw[:i]+b'\n'+block.encode('utf8')+raw[i:])
p=R/maintenance[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab156完整运行层与队列\n\n'+block.replace('> ','').rstrip()+'\n').encode('utf8'))
p=R/maintenance[3];raw=p.read_bytes().decode('utf8');document=json.loads(raw)
family=next(f for f in document['families'] if f['family']=='混元 Hunyuan');old_family=copy.deepcopy(family)
items=[v for v in family.values() if isinstance(v,list) and any(isinstance(e,dict) and e.get('name')=='翻译与专用模型' for e in v)];assert len(items)==1
entry=next(e for e in items[0] if isinstance(e,dict) and e.get('name')=='翻译与专用模型');old_entry=copy.deepcopy(entry)
next_text='按reservation-translation-run-v1/adoption-next.md直接实现Lab156四候选融合与教学PTQ/成本，再四候选和实验正式整合。'
entry['state']='original_lab_run_layer_done_fusion_quantization_pending';entry['next']=next_text
run={'reading':'reading/reservation-translation-run-v1.md','manifest':'manifests/reservation-translation-run-v1.json','acceptance':'reservation-translation-run-acceptance-v1.json',
     'validation_plan_checks':15,'report_checks':17,'queue_checks':18,'two_6_vs_2_plus_4_equal':True,'tensor_leaves_each':343,'updates_actual_repeated':24,'neural_backward_calls':48,
     'diagnostic_test_condition_OOD_joint':0,'intervention_joint_pairs':0,'intervention_pairs':16,'missing_seeds':[29,43],'three_seed_mean':None,
     'outside_package_members':11,'outside_rows_equal':16,'completed_queue_reopen_new_inference':0,'full_CPU_plan_updates':15000,'full_CPU_plan_executed':False,
     'fusion':False,'quantization':False,'GPU_DDP_runtime':False,'formal_integration':False}
entry['original_lab_run']=run;family['state']='language_multimodal_formal_done_translation_run_layer_ready_fusion_quantization_pending';family['next']=next_text
family['reading_records'].append('reading/reservation-translation-run-v1.md')
start=raw.rfind('{',0,raw.index('翻译与专用模型'));decoded,extent=json.JSONDecoder().raw_decode(raw[start:]);assert decoded==old_entry
end=start+extent-1;prefix=raw[:end];trim=prefix.rstrip();tail=prefix[len(trim):]
lines=json.dumps({'original_lab_run':run},ensure_ascii=False,indent=2).splitlines()[1:-1]
updated=trim+',\n'+'\n'.join('        '+line for line in lines)+tail+raw[end:]
def replace_value(s,a,b,n):
    a=json.dumps(a,ensure_ascii=False);b=json.dumps(b,ensure_ascii=False);assert s.count(a)==n;return s.replace(a,b)
updated=replace_value(updated,old_entry['state'],entry['state'],1);updated=replace_value(updated,old_family['state'],family['state'],1)
assert old_entry['next']==old_family['next'];updated=replace_value(updated,old_entry['next'],next_text,2)
record='        '+json.dumps('reading/reservation-translation-core-v1.md');assert updated.count(record)==1
updated=updated.replace(record,record+',\n        '+json.dumps('reading/reservation-translation-run-v1.md'),1)
assert json.loads(updated)==document;p.write_bytes(updated.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in maintenance],'other_families_unchanged':True,'historical_translation_stages_preserved':True,'mixed_newlines_preserved':True})
old=read(R/'research/manifests/reservation-translation-core-v1.json');new_sources=read(D/'sources.json')
for row in new_sources:row['scope']='partial lock API documentation; Windows tested, Unix branch not executed'
ignored=set(subprocess.check_output(['git','ls-files','--others','--ignored','--exclude-standard','--','labs/156-reservation-translation'],cwd=R).decode('utf8').splitlines())
lab_files=[lock(p) for p in sorted(L.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in ignored]
assert not any(x['path'].endswith('checkpoint.pt') for x in lab_files)
save(R/'research/manifests/reservation-translation-run-v1.json',{'version':'reservation-translation-run-v1','parent_commit':PARENT,'lab_files':lab_files,
     'source_locks':old['source_locks']+new_sources,'candidate_locks':old['candidate_locks'],'experiment_design':old['experiment_design'],
     'new_sources_partial_read':2,'new_full_reading_credit':0,'new_Datawhale_credit':0,'preservation':read(D/'preservation-check.json'),
     'execution':read(D/'execution-summary.json'),'package':read(D/'package-checks.json')['archive'],'full_CPU_plan':lock(L/'plans/cpu-full-v1/plan.json'),
     'formal_content':361,'navigation':7,'new_formal_pages':0,'full_training_executed':False,'GPU_runs':0,'whole_book_complete':False,'public_release':False})
evidence=[lock(p) for p in sorted(D.iterdir()) if p.is_file() and p.suffix in {'.json','.log','.md'} and not p.name.startswith('finish-')]
evidence+=[lock(R/'research/reading/reservation-translation-run-v1.md'),lock(R/'research/manifests/reservation-translation-run-v1.json')]
save(R/'research/reservation-translation-run-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal':'active','parent_commit':PARENT,
     'run_layer_stage_passed':True,'complete_lab_acceptance':False,'formal_acceptance':False,'run_layer':run,'preservation':read(D/'preservation-check.json'),
     'formal_content':361,'navigation':7,'new_full_reading_credit':0,'new_Datawhale_credit':0,'new_upstream_weights':0,'new_dependency_installs':0,
     'model_API_calls':0,'GPU_runs':0,'agents_spawned':0,'public_release':False,'whole_book_complete':False,'failed_queue_v1_retained':True,
     'total_attempted_neural_calls_known':False,'next':'research/reservation-translation-run-v1/adoption-next.md','evidence':evidence})
print(json.dumps({'passed':True,'lab_files':len(lab_files),'lab_bytes':sum(x['bytes'] for x in lab_files),'source_locks':len(old['source_locks'])+2,'goal':'active'}))
