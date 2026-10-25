from pathlib import Path
from collections import Counter
import copy,datetime,hashlib,json,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';PARENT='fabce9d09b060c9f937a7eca3fd40f0b322f618f'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==PARENT
labels=['codec-v1','calibration-base-v1','calibration-fusion-v1','queue-evaluation-v1','report-routing-v1','package-v1','plan-v1','preservation-v1']
labels += ['probe-'+kind+'-'+bits+'-v1' for kind in ['base','fusion'] for bits in ['fp32','int4','int8']]
for name in labels:assert read(D/(name+'.status.json'))['exit_code']==0,name
for name in ['codec-checks','queue-evaluation-checks','report-routing-checks','package-checks','plan-checks','preservation-check']:assert read(D/(name+'.json'))['passed'],name
calibration_calls=Counter();calibration_rows=0;calibration_by_kind={}
for kind in ['base','fusion']:
    x=read(L/'ptq-v1'/kind/'calibration-results.json');c=Counter(x['baseline_model_calls'])
    for trial in x['trials']:c.update(trial['model_calls'])
    assert len(x['trials'])==6 and x['contract']['rows']==8 and x['updates']==0 and x['neural_backward_calls']==0
    calibration_by_kind[kind]=dict(c);calibration_calls.update(c);calibration_rows+=c['encoder_rows']
evaluation=read(D/'queue-evaluation-checks.json');package=read(D/'package-checks.json')
parts={'calibration':dict(calibration_calls),'fresh_probes':evaluation['fresh_probe_calls'],'partial_resume_queues':evaluation['new_recovery_queue_calls'],'outside_package':package['actual_calls']}
calls=Counter()
for value in parts.values():calls.update(value)
assert calibration_rows==112 and calls['encoder_rows']==400
execution={'actual_neural_call_groups':parts,'actual_neural_calls_total':dict(calls),'calibration_by_kind':calibration_by_kind,
           'calibration_model_input_rows':calibration_rows,'fresh_probe_input_rows':evaluation['fresh_probe_input_rows'],'recovery_input_rows':evaluation['recovery_input_rows'],
           'outside_package_input_rows':package['new_model_input_rows'],'all_model_input_rows':calls['encoder_rows'],'new_provider_generation':0,
           'neural_backward_calls':0,'optimizer_updates':0,'full_training_executed':False,'GPU_runs':0,'native_low_bit_execution':False,
           'scope':'400 input-row evaluations include 112 teacher-forced calibration rows and 288 generation rows; encoder/decoder counters are actual repeated work, not distinct examples'}
save(D/'execution-summary.json',execution)
block='''> **最新续作定位（Lab156 PTQ与F/PTQ恢复队列）**：2026-10-26，Goal active，父fabce9d0。SFT/F真实int4/int8打包、独立回读、训练子集校准、六后端队列/报告及项目外恢复已完成；见PTQ_GUIDE/AMENDMENTS_05、reading/reservation-translation-ptq-v1.md和reservation-translation-ptq-acceptance-v1.json。

> **实际检查**：31格式、42队列/评价、8报告路由检查通过；25成员包外六后端各16条逐字一致，完成复开0推理。训练前8条校准，两模型int4选0.99、int8选1.0；SFT/F int4包632913/767296字节，回读仍FP32。六条件全0/16，原始输出变化12/4/11/3条，不作无损或加速结论。实际校准112+生成288=400模型输入行，0反向/更新；计时为单次整个驱动/进程观测。

> **直接下一与边界**：按reservation-translation-ptq-v1/adoption-next.md进入翻译专题、三篇带读、Lab156共5正式页及合同/KL/packed开销交互与站点验收，不继续无边界扩张实验审计。完整CPU三seed/GPU为设计，PTQ计划90命令/训练前64条未执行；用户只要求完整实验设计，不强制采购GPU或跑完整训练。504个旧Lab156文件保持，5修改有原样快照；266源锁/4263个Lab155文件/4候选/设计保持。正式361+7未变，新增4份一手API片段，0全文/Datawhale信用/上游权重/安装/模型API/GPU/代理/云费/听核/浏览器。全家族17方向/逐篇/最终公开验收继续；私有备份，未公开/complete。

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in maintenance:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel
for rel in maintenance[:2]:
    p=R/rel;raw=p.read_bytes();i=raw.index(b'\n')+1;p.write_bytes(raw[:i]+b'\n'+block.encode('utf8')+raw[i:])
p=R/maintenance[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-26：Lab156真实PTQ与F/PTQ恢复队列\n\n'+block.replace('> ','').rstrip()+'\n').encode('utf8'))
p=R/maintenance[3];raw=p.read_bytes().decode('utf8');document=json.loads(raw)
family=next(f for f in document['families'] if f['family']=='混元 Hunyuan');old_family=copy.deepcopy(family)
entry=next(e for e in family['entries'] if e.get('name')=='翻译与专用模型');old_entry=copy.deepcopy(entry)
next_text='按reservation-translation-ptq-v1/adoption-next.md直接做翻译专题、三篇带读、Lab156共5正式页及合同/KL/packed开销交互和站点验收；完整训练/GPU继续保留真实设计状态。'
entry['state']='original_lab_PTQ_and_backend_queue_done_formal_integration_pending';entry['next']=next_text
ptq={'reading':'reading/reservation-translation-ptq-v1.md','manifest':'manifests/reservation-translation-ptq-v1.json','acceptance':'reservation-translation-ptq-acceptance-v1.json',
     'codec_checks':31,'queue_evaluation_checks':42,'report_routing_checks':8,'group_size':64,'bits':[4,8],'calibration_train_rows':8,
     'selected_clip_int4':0.99,'selected_clip_int8':1.0,'base_int4_package_bytes':632913,'fusion_int4_package_bytes':767296,
     'native_low_bit_execution':False,'all_six_joint_rates':0,'each_evaluation_rows':16,'changed_raw_rows_base_int4_int8_fusion_int4_int8':[12,4,11,3],
     'outside_package_members':25,'outside_backends':6,'outside_rows_equal_each':16,'completed_reopen_new_inference':0,'all_model_input_rows':400,
     'neural_backward_calls':0,'optimizer_updates':0,'full_PTQ_plan_commands':90,'full_PTQ_plan_calibration_rows':64,'full_PTQ_plan_seeds':[17,29,43],
     'full_PTQ_plan_executed':False,'fusion_batch_queue':True,'PTQ':True,'formal_integration':False,'new_partial_sources':4,'new_full_reading_credit':0,'new_Datawhale_credit':0}
entry['original_lab_ptq']=ptq;family['state']='language_multimodal_formal_done_translation_PTQ_ready_formal_pending';family['next']=next_text
family['reading_records'].append('reading/reservation-translation-ptq-v1.md')
start=raw.rfind('{',0,raw.index('翻译与专用模型'));decoded,extent=json.JSONDecoder().raw_decode(raw[start:]);assert decoded==old_entry
end=start+extent-1;prefix=raw[:end];trim=prefix.rstrip();tail=prefix[len(trim):]
lines=json.dumps({'original_lab_ptq':ptq},ensure_ascii=False,indent=2).splitlines()[1:-1]
updated=trim+',\n'+'\n'.join('        '+line for line in lines)+tail+raw[end:]
def replace_value(s,a,b,n):
    a=json.dumps(a,ensure_ascii=False);b=json.dumps(b,ensure_ascii=False);assert s.count(a)==n;return s.replace(a,b)
updated=replace_value(updated,old_entry['state'],entry['state'],1);updated=replace_value(updated,old_family['state'],family['state'],1)
assert old_entry['next']==old_family['next'];updated=replace_value(updated,old_entry['next'],next_text,2)
record='        '+json.dumps('reading/reservation-translation-fusion-v1.md');assert updated.count(record)==1
updated=updated.replace(record,record+',\n        '+json.dumps('reading/reservation-translation-ptq-v1.md'),1)
assert json.loads(updated)==document;p.write_bytes(updated.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in maintenance],'other_families_unchanged':True,'historical_translation_stages_preserved':True})
old=read(R/'research/manifests/reservation-translation-fusion-v1.json');new_sources=read(D/'sources.json')
scopes=['partial rint docstring lines 3735-3776','partial frombuffer docstring lines 1600-1654','partial GetProcessMemoryInfo docs lines 56-110','partial PROCESS_MEMORY_COUNTERS_EX docs lines 56-107']
for row,scope in zip(new_sources,scopes):row['scope']=scope
sources=old['source_locks']+new_sources;assert len(sources)==266
ignored=set(subprocess.check_output(['git','ls-files','--others','--ignored','--exclude-standard','--','labs/156-reservation-translation'],cwd=R).decode('utf8').splitlines())
lab_files=[lock(p) for p in sorted(L.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in ignored]
assert not any(x['path'].endswith('checkpoint.pt') for x in lab_files)
save(R/'research/manifests/reservation-translation-ptq-v1.json',{'version':'reservation-translation-ptq-v1','parent_commit':PARENT,'lab_files':lab_files,
     'source_locks':sources,'candidate_locks':old['candidate_locks'],'experiment_design':old['experiment_design'],'new_external_source_snapshots':4,
     'new_full_reading_credit':0,'new_Datawhale_credit':0,'preservation':read(D/'preservation-check.json'),'execution':execution,
     'package':package['archive'],'full_PTQ_plan':lock(L/'plans/ptq-full-v1/plan.json'),'formal_content':361,'navigation':7,'new_formal_pages':0,
     'full_training_executed':False,'PTQ_implemented':True,'fusion_batch_queue_implemented':True,'native_low_bit_execution':False,'whole_book_complete':False,'public_release':False})
evidence=[lock(p) for p in sorted(D.iterdir()) if p.is_file() and p.suffix in {'.json','.log','.md'} and not p.name.startswith('finish-')]
evidence += [lock(R/'research/reading/reservation-translation-ptq-v1.md'),lock(R/'research/manifests/reservation-translation-ptq-v1.json')]
save(R/'research/reservation-translation-ptq-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal':'active','parent_commit':PARENT,
     'PTQ_backend_queue_stage_passed':True,'complete_lab_acceptance':False,'formal_acceptance':False,'PTQ':ptq,'preservation':read(D/'preservation-check.json'),
     'formal_content':361,'navigation':7,'new_partial_source_readings':4,'new_full_reading_credit':0,'new_Datawhale_credit':0,'new_upstream_weights':0,
     'new_dependency_installs':0,'model_API_calls':0,'GPU_runs':0,'agents_spawned':0,'public_release':False,'whole_book_complete':False,
     'next':'research/reservation-translation-ptq-v1/adoption-next.md','evidence':evidence})
print(json.dumps({'passed':True,'lab_files':len(lab_files),'lab_bytes':sum(x['bytes'] for x in lab_files),'source_locks':len(sources),'model_input_rows':calls['encoder_rows'],'goal':'active'}))
