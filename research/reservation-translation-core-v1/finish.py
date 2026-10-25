from pathlib import Path
import copy,datetime,hashlib,json,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
PARENT='331c5e76e21ff91ff1d4347b2244ee729b4c90a6'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==PARENT
for name in ['core-v2','recovery-v1','package-v1','preservation-v1']:
    assert read(D/(name+'.status.json'))['exit_code']==0
for item in read(D/'run-plan.json'):assert read(D/(item['label']+'.status.json'))['exit_code']==0
for name in ['core-checks-v2','recovery-checks','package-checks','preservation-check']:assert read(D/(name+'.json'))['passed']
assert read(D/'teacher-continuous-v1.status.json')['exit_code']==read(D/'sft-continuous-v1.status.json')['exit_code']==1
block='''> **最新续作定位（Lab156神经核心与恢复）**：2026-10-25，Goal active，父331c5e76。teacher7540736/student1009664参数，SFT/教师前缀Doff/学生前缀Don与CPU训练恢复、输入专用包已完成。详reading/reservation-translation-core-v1.md、NEURAL_GUIDE/AMENDMENTS_02及reservation-translation-core-acceptance-v1.json。

> **实际检查**：29机制/11坏checkpoint与弱教师门槛拒绝通过；四组12与新进程5+7全部状态同，teacher643/三student各343张量叶，三学生初始化同。96重复诊断更新/192神经反向，最长仍12；四组验证均0/8，教师90%前提未满足。13成员包外四模型16输入及改ID内容一致，共192实际输入行；四组测试8+条件OOD8均0/16，不冒称能力或完整测试。

> **直接下一与边界**：按reservation-translation-core-v1/adoption-next.md做分块验证/完整预算、可恢复全输入队列/分项与配对汇总、F四候选融合、教学PTQ和成本，再四候选及实验页正式整合。旧Lab156有82文件保持、README有快照，257旧源+3新选段源/4263个Lab155文件/4候选/设计保持。首轮step0接口失败0更新、详细前向未落盘，不补编。完整训练/三seed/GPU/DDP/融合/量化未完成；正式361+7不变。0论文全文/新Datawhale信用/上游权重/安装/API/GPU/代理/费用/听核/浏览器。全家族17方向/逐篇/最终公开验收继续，私有备份，未公开/complete。

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in maintenance:assert (R/rel).read_bytes()==(D/'before'/rel).read_bytes(),rel
for rel in maintenance[:2]:
    p=R/rel;raw=p.read_bytes();i=raw.index(b'\n')+1;p.write_bytes(raw[:i]+b'\n'+block.encode('utf8')+raw[i:])
p=R/maintenance[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab156神经核心与恢复\n\n'+block.replace('> ','').rstrip()+'\n').encode('utf8'))
p=R/maintenance[3];raw=p.read_bytes().decode('utf8');document=json.loads(raw)
family=next(f for f in document['families'] if f['family']=='混元 Hunyuan');old_family=copy.deepcopy(family)
items=[v for v in family.values() if isinstance(v,list) and any(isinstance(e,dict) and e.get('name')=='翻译与专用模型' for e in v)]
assert len(items)==1;entry=next(e for e in items[0] if isinstance(e,dict) and e.get('name')=='翻译与专用模型')
old_entry=copy.deepcopy(entry)
next_text='按reservation-translation-core-v1/adoption-next.md继续Lab156完整运行层/可恢复输入队列、F融合与PTQ，再四候选和实验正式整合。'
entry['state']='original_lab_neural_core_recovery_done_run_fusion_quantization_pending';entry['next']=next_text
core={'reading':'reading/reservation-translation-core-v1.md','manifest':'manifests/reservation-translation-core-v1.json',
      'acceptance':'reservation-translation-core-acceptance-v1.json','runs':'labs/156-reservation-translation/runs/core-v2',
      'teacher_parameters':7540736,'student_parameters':1009664,'mechanism_checks':29,'bad_checkpoint_checks':11,
      'four_12_vs_5_plus_7_state_equal':True,'updates_actual_repeated':96,'neural_backward_calls':192,'longest_run':12,
      'validation_joint_each':0,'teacher_prerequisite_met':False,'package_members':13,'outside_rows_each_model':16,
      'models_in_package':4,'package_total_input_rows_with_repeats':192,'test_and_condition_OOD_joint_each':0,
      'full_training':False,'fusion':False,'quantization':False,'GPU_DDP_runtime':False,'formal_integration':False}
entry['original_lab_core']=core
family['state']='language_multimodal_formal_done_translation_neural_core_ready_full_lab_pending';family['next']=next_text
family['reading_records'].append('reading/reservation-translation-core-v1.md')
# Preserve mixed newline historical bytes; insert one property and replace only owned values.
start=raw.rfind('{',0,raw.index('翻译与专用模型'));decoded,extent=json.JSONDecoder().raw_decode(raw[start:]);assert decoded==old_entry
end=start+extent-1;prefix=raw[:end];trim=prefix.rstrip();tail=prefix[len(trim):]
lines=json.dumps({'original_lab_core':core},ensure_ascii=False,indent=2).splitlines()[1:-1]
updated=trim+',\n'+'\n'.join('        '+line for line in lines)+tail+raw[end:]
def replace_value(s,a,b,n):
    a=json.dumps(a,ensure_ascii=False);b=json.dumps(b,ensure_ascii=False);assert s.count(a)==n;return s.replace(a,b)
updated=replace_value(updated,old_entry['state'],entry['state'],1);updated=replace_value(updated,old_family['state'],family['state'],1)
assert old_entry['next']==old_family['next'];updated=replace_value(updated,old_entry['next'],next_text,2)
record='        '+json.dumps('reading/reservation-translation-data-v1.md');assert updated.count(record)==1
updated=updated.replace(record,record+',\n        '+json.dumps('reading/reservation-translation-core-v1.md'),1)
assert json.loads(updated)==document;p.write_bytes(updated.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in maintenance],
      'other_families_unchanged':True,'prior_intake_data_code_records_preserved':True,'before_snapshot':'research/reservation-translation-core-v1/before'})
old=read(R/'research/manifests/reservation-translation-data-v1.json');new_sources=read(D/'sources.json')
for row in new_sources:row['scope']='partial source/doc reading only; see reading/reservation-translation-core-v1.md'
ignored={p for p in subprocess.check_output(['git','ls-files','--others','--ignored','--exclude-standard','--','labs/156-reservation-translation'],cwd=R).decode('utf8').splitlines()}
lab_files=[lock(p) for p in sorted(L.rglob('*')) if p.is_file() and p.relative_to(R).as_posix() not in ignored]
assert not any(x['path'].endswith('checkpoint.pt') for x in lab_files)
save(R/'research/manifests/reservation-translation-core-v1.json',{
 'version':'reservation-translation-core-v1','parent_commit':PARENT,'lab_files':lab_files,
 'source_locks':old['source_locks']+new_sources,'candidate_locks':old['candidate_locks'],'experiment_design':old['experiment_design'],
 'new_sources':3,'new_sources_partial_read':3,'new_full_reading_credit':0,'new_Datawhale_credit':0,
 'preservation':read(D/'preservation-check.json'),'actual_training':read(D/'recovery-checks.json'),'input_package':read(D/'package-checks.json')['archive'],
 'formal_content':361,'navigation':7,'new_formal_pages':0,'upstream_weights_downloaded':0,'dependency_installs':0,'GPU_runs':0,'API_calls':0,
 'whole_book_complete':False,'public_release':False})
# Only closed command logs/status files enter this snapshot; this finish log is still open.
evidence=[lock(p) for p in sorted(D.iterdir()) if p.is_file() and p.suffix in {'.json','.log','.md'} and not p.name.startswith('finish-')]
evidence+=[lock(R/'research/reading/reservation-translation-core-v1.md'),lock(R/'research/manifests/reservation-translation-core-v1.json')]
save(R/'research/reservation-translation-core-acceptance-v1.json',{
 'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal':'active','parent_commit':PARENT,
 'neural_core_stage_passed':True,'complete_lab_acceptance':False,'formal_acceptance':False,'core':core,
 'package_models_test_OOD_joint':{m:v['summary']['joint_rate'] for m,v in read(D/'package-checks.json')['models'].items()},
 'preservation':read(D/'preservation-check.json'),'failed_initial_updates':0,'failed_initial_neural_calls':'not captured',
 'pure_tensor_backward_calls':8,'upstream_weights_downloaded':0,'new_dependency_installs':0,'API_calls':0,'GPU_runs':0,
 'new_full_reading_credit':0,'new_Datawhale_credit':0,'agents_spawned':0,'public_release':False,'whole_book_complete':False,
 'next':'research/reservation-translation-core-v1/adoption-next.md','evidence':evidence})
print(json.dumps({'passed':True,'lab_files':len(lab_files),'lab_bytes':sum(x['bytes'] for x in lab_files),'source_locks':len(old['source_locks'])+3,'goal':'active'}))
