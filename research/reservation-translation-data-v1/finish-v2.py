from pathlib import Path
import copy,datetime,hashlib,json,re,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
PARENT='0591448491b5b0e77a9b6244210ada98a82171ad'
def read(p):return json.loads(p.read_text('utf8'))
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==PARENT
for label in ['data-v2b','inputs-v2','package-v2','pairs-v1','prepare-cli-v1','preservation-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
assert read(D/'data-v2.status.json')['exit_code']==2
assert read(D/'package-v1.status.json')['exit_code']==1
for name in ['data-checks-v2','input-checks-v2','package-checks-v2','pair-checks','prepare-cli-checks','preservation-check']:
    assert read(D/(name+'.json'))['passed']
for p in [L/'README.md',L/'AMENDMENTS_01.md',R/'research/reading/reservation-translation-data-v1.md',D/'adoption-next.md']:
    text=p.read_text('utf8');assert '\ufffd' not in text
    for target in re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)',text):
        if '://' not in target:assert (p.parent/target.split('#')[0]).exists(),target

block='''> **最新续作定位（Lab156预约通知数据与独立评分）**：2026-10-25，Goal active，父05914484。原创data-v2完整5632条、诊断40条，prepared-v2词表/输入处理、独立语义与结构评分、16对数字/编号干预和项目外评分包已完成。详reading/reservation-translation-data-v1.md及reservation-translation-data-acceptance-v1.json。

> **实际检查**：65项数据评分检查、3072解析往返、5632参考正对照/16类负对照，12项输入检查和已知片段逐字往返；干预32正/16旧译文负例通过。9成员包外8行完整结果一致，准备入口4文件一致。均为生成/评分对照，0模型前向/反向/更新。完整OOD未知输入/目标片段2004/928，诊断词表亦有UNK，未声称模型质量。

> **直接下一与边界**：按reservation-translation-data-v1/adoption-next.md继续teacher/student、SFT/蒸馏/融合、12步与5+7恢复及包外推理，再四翻译候选正式整合。基本输入上限修为192/目标128，融合须另测。正式361+7、旧257源锁/4263个Lab155文件/4候选/设计/依赖保持。v1语法/空白与tuple-list比对失败留证，当前v2通过。0新阅读信用/权重/安装/API/GPU/代理/费用/听核/浏览器；全家族17方向/Datawhale/最终公开验收继续，私有备份，未公开/complete。

'''
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
# First attempt already wrote these three correct append-only updates; verify, do not duplicate.
for rel in maintenance[:2]:
    original=(D/'before'/rel).read_bytes();idx=original.index(b'\n')+1
    assert (R/rel).read_bytes()==original[:idx]+b'\n'+block.encode('utf8')+original[idx:]
original=(D/'before'/maintenance[2]).read_bytes()
assert (R/maintenance[2]).read_bytes()==original+('\n\n## 2026-10-25：Lab156预约通知数据与独立评分\n\n'+block.replace('> ','')).encode('utf8')
assert (R/maintenance[3]).read_bytes()==(D/'before'/maintenance[3]).read_bytes()
p=R/maintenance[3];raw=p.read_bytes().decode('utf8');document=json.loads(raw)
family=next(f for f in document['families'] if f['family']=='混元 Hunyuan');old_family=copy.deepcopy(family)
entries=[v for v in family.values() if isinstance(v,list) and any(isinstance(e,dict) and e.get('name')=='翻译与专用模型' for e in v)]
assert len(entries)==1
entry=next(e for e in entries[0] if isinstance(e,dict) and e.get('name')=='翻译与专用模型')
entry['state']='original_lab_data_scoring_ready_neural_core_pending'
next_text='按reservation-translation-data-v1/adoption-next.md直接实现Lab156教师学生与12步/5+7恢复，再蒸馏融合量化、推理评估和四候选正式整合。'
entry['next']=next_text
entry['original_lab_data']={'lab':'labs/156-reservation-translation','reading':'reading/reservation-translation-data-v1.md',
 'manifest':'manifests/reservation-translation-data-v1.json','acceptance':'reservation-translation-data-acceptance-v1.json',
 'current_data':'data-v2','current_prepared':'prepared-v2','current_scorer_package':'scorer-package-v2',
 'full_rows':5632,'diagnostic_rows':40,'counterfactual_pairs':16,'data_checks':65,'input_checks':12,
 'factorial_parse_roundtrips':3072,'negative_controls':16,'package_members':9,'outside_scored_rows':8,
 'model_forward':0,'autograd':0,'optimizer_updates':0,'formal_integration':False,'new_reading_credit':0}
family['state']='language_multimodal_formal_done_translation_data_scoring_ready_neural_pending';family['next']=next_text
assert 'reading/reservation-translation-data-v1.md' not in family['reading_records']
family['reading_records'].append('reading/reservation-translation-data-v1.md')
# The historic registry deliberately contains mixed CRLF/LF blocks. Preserve them.
field_start=raw.index('翻译与专用模型');object_start=raw.rfind('{',0,field_start)
original_entry,extent=json.JSONDecoder().raw_decode(raw[object_start:])
assert original_entry['state']=='adopted_code_checked_protocol_ready_original_lab_pending'
close=object_start+extent-1
before_close=raw[:close];without_space=before_close.rstrip();tail_space=before_close[len(without_space):]
new_property=json.dumps({'original_lab_data':entry['original_lab_data']},ensure_ascii=False,indent=2).splitlines()[1:-1]
updated=without_space+',\n'+'\n'.join('        '+line for line in new_property)+tail_space+raw[close:]
def replace_value(text,old,new,count):
    a=json.dumps(old,ensure_ascii=False);b=json.dumps(new,ensure_ascii=False)
    assert text.count(a)==count,(old,text.count(a))
    return text.replace(a,b)
updated=replace_value(updated,original_entry['state'],entry['state'],1)
updated=replace_value(updated,old_family['state'],family['state'],1)
assert original_entry['next']==old_family['next']
updated=replace_value(updated,original_entry['next'],next_text,2)
record='        '+json.dumps('reading/hunyuan-mt-code-v1.md')
assert updated.count(record)==1
updated=updated.replace(record,record+',\n        '+json.dumps('reading/reservation-translation-data-v1.md'),1)
assert json.loads(updated)==document
p.write_bytes(updated.encode('utf8'))
save(D/'maintenance-update.json',{'files':[lock(R/rel) for rel in maintenance],
 'other_families_unchanged':True,'historical_translation_intake_and_code_adoption_preserved':True,
 'before_snapshot':'research/reservation-translation-data-v1/before'})

old=read(R/'research/manifests/hunyuan-mt-code-v1.json')
lab_files=[lock(p) for p in sorted(L.rglob('*')) if p.is_file()]
save(R/'research/manifests/reservation-translation-data-v1.json',{
 'version':'reservation-translation-data-v1','parent_commit':PARENT,'lab_files':lab_files,
 'source_locks':old['source_locks'],'candidate_locks':old['candidates'],'experiment_design':old['experiment_design'],
 'original_sources_only':True,'new_source_files':0,'new_reading_credit':0,
 'formal_content':361,'navigation':7,'new_formal_pages':0,
 'current_versions':{'data':'data-v2','prepared':'prepared-v2','interventions':'interventions-v1','scorer_package':'scorer-package-v2'},
 'full_split_counts':{s:v['count'] for s,v in read(L/'data-v2/full/manifest.json')['splits'].items()},
 'diagnostic_split_counts':{s:v['count'] for s,v in read(L/'data-v2/diagnostic/manifest.json')['splits'].items()},
 'preservation':read(D/'preservation-check.json'),'actual_execution':{'model_forward':0,'autograd':0,'optimizer_updates':0,'API_calls':0,'GPU_runs':0,'dependency_installs':0},
 'whole_book_complete':False,'public_release':False})
evidence=[lock(p) for p in sorted(D.iterdir()) if p.is_file() and p.suffix in {'.json','.log','.md'}]
evidence+=[lock(R/'research/reading/reservation-translation-data-v1.md'),lock(R/'research/manifests/reservation-translation-data-v1.json')]
save(R/'research/reservation-translation-data-acceptance-v1.json',{
 'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':PARENT,'goal':'active',
 'data_and_scorer_stage_passed':True,'complete_lab_acceptance':False,'formal_acceptance':False,
 'full_rows':5632,'diagnostic_rows':40,'counterfactual_pairs':16,'counterfactual_rows':32,
 'checks':{'data_protocol':65,'input_protocol':12,'factorial_roundtrips':3072,'reference_rows_scored':5632,
 'negative_classes':16,'pair_positive_rows':32,'stale_translation_negative_rows':16,'outside_package_members':9,
 'outside_package_checked_files':8,'outside_scored_rows':8,'outside_prepared_identical_files':4},
 'longest_input_EOS':148,'longest_target_BOS_EOS':71,'input_limit':192,'target_limit':128,
 'full_OOD_unknown_tokens':{'input':2004,'target':928},'zero_model_execution':True,
 'new_full_reading_credit':0,'new_Datawhale_credit':0,'weights_downloaded':0,'dependency_installs':0,'API_calls':0,'GPU_runs':0,'agents_spawned':0,
 'formal_content':361,'navigation':7,'preservation':read(D/'preservation-check.json'),
 'historical_failures_retained':['data-v2.status.json exit2 after script preparation failed','package-v1.status.json exit1 tuple/list comparison','finish-v1.status.json exit1 mixed newline registry exact-block guard; three correct maintenance appends retained'],
 'next':'research/reservation-translation-data-v1/adoption-next.md','whole_book_complete':False,'public_release':False,'evidence':evidence})
print(json.dumps({'passed':True,'lab_files':len(lab_files),'lab_bytes':sum(f['bytes'] for f in lab_files),'formal':361,'navigation':7,'goal':'active'}))
