from pathlib import Path
import json,hashlib,subprocess,re,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/151-preserve-edits'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['views-v1','view-check-v1','training-check-v1','generation-clean-full-v1','generation-clean-full-v2','generation-check-v2','evaluation-check-v2','gallery-v1','runtime-docs-v2','package-v1','preservation-v1','inventories-v1']:assert read(D/(name+'.status.json'))['exit_code']==0,name
for name in ['generation-check-v1','evaluation-check-v1','runtime-docs-v1']:assert read(D/(name+'.status.json'))['exit_code']==1,name
pres=read(D/'preservation-check.json');assert pres['passed']
package=read(D/'package-workflow-check.json');assert package['passed'] and package['members']==5223 and package['member_bytes']==18001160
files=read(D/'lab-file-index.json');assert len(files)==package['members']
for row in files:assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
for row in package['archive_files']:assert rec(L/row['path'])['sha256']==row['sha256']
training=read(L/'results/training-check-v1/result.json');generation=read(L/'results/generation-check-v2/result.json');evaluation=read(L/'results/evaluation-check-v2/result.json')
assert all(r['passed'] for r in [training,generation,evaluation]) and len(generation['runs'])==33
assert [c['tensors'] for c in training['comparisons']]==[254,257,257] and all(len(v)==27 for v in training['bad_state_rejections'].values())
assert len(generation['recovery_comparisons'])==13 and len(generation['bad_state_rejections'])==29 and evaluation['check_count']==15
assert evaluation['primary_request_count']==18 and evaluation['primary_counts']['valid']==18 and all(v==0 for k,v in evaluation['primary_counts'].items() if k!='valid')
local_generation=sum(generation['physical_model_work'].values())+32;local_training=training['physical_execution']['total_Editor_forwards'];outside=sum(package['outside_physical_generation'].values())+package['outside_physical_training']['total_Editor_forwards']
assert (local_generation,local_training,outside)==(717,108,793)
counts={'logical_updates_per_model':6,'local_training_Editor_forwards':108,'local_generation_Editor_entries':717,'local_total_Editor_entries':825,'outside_total_Editor_entries':793,'combined_Editor_entries':1618,'local_optimizer_updates':36,'outside_optimizer_updates':36,'combined_optimizer_updates':72,'combined_backward_calls':144,'training_bad_states_per_arm':27,'generation_resume_cases':13,'generation_bad_states':29,'file_scoring_checks':15,'view_read_checks':13,'primary_quality_requests':18,'primary_strict_success':0,'cached_duplicate_controls':8,'new_partial_source_records':3,'new_full_source_credit':0}
save(D/'counts.json',counts)
ledger=R/'research/reading/preserve-edits-runtime-files-v1.jsonl';records=[json.loads(x) for x in ledger.read_bytes().splitlines()];assert len(records)==3 and all(r['status']=='partial_source_read' for r in records)
for r in records:assert rec(R/r['path'])['sha256']==r['sha256']
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
locked=sorted(D.glob('*.py'))+sorted(D.glob('*.md'))+sorted(L.glob('*.py'))+sorted(L.glob('*.md'))+[L/'plan-v1.json',L/'runtime-adopted-v1.json',ledger,R/'research/reading/preserve-edits-recovery-v1.md']
save(D/'final-draft-source-lock.json',[rec(p) for p in locked])
manifest={'date':'2026-10-24','parent_commit':parent,'original_lab':151,'scope':'Real short CPU training/generation recovery and independent evaluation, not full learning','lab_index':rec(D/'lab-file-index.json'),'source_lock':rec(D/'final-draft-source-lock.json'),'counts':counts,'views':rec(L/'views-v1/manifest.json'),'runtime_adoption':rec(L/'runtime-adopted-v1.json'),'package':rec(D/'package-workflow-check.json'),'local_only_tensor_files':rec(D/'local-tensor-index.json'),'outside_only_tensor_files':rec(D/'outside-tensor-index.json'),'cache_index':rec(D/'cache-file-index.json'),'partial_reading_ledger':rec(ledger),'PyTorch_pinned_commit':read(D/'runtime-doc-sources.json')['revision'],'source_scope':'Two official adopted documentation ranges plus a 21-line installed writer constructor. No full framework reading or Datawhale credit.','failure_records':['generation-check-v1.log','evaluation-check-v1.log','runtime-docs-v1.log'],'historical_source_before_directories':['before-generation-pairing','before-export-check','before-evaluator-error-handling','before-evaluator-stack-error'],'license_scope':'Original lab assets/runtime plus pinned-source metadata. No upstream snapshots, dependencies, fonts, weights or optimizer tensors committed.'}
save(R/'research/manifests/preserve-edits-recovery-v1.json',manifest)
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_CPU_workflow':True,'counts':counts,'outside_package_members':5223,'outside_package_member_bytes':18001160,'local_pt_files_including_negative_fixtures':read(D/'local-tensor-index.json')['count'],'outside_pt_files_including_negative_fixtures':read(D/'outside-tensor-index.json')['count'],'complete_experiment_design':True,'CPU_training_generation_recovery_implemented':True,'file_level_evaluation_and_actual_read_audit_implemented':True,'full_learning_matrix_completed':False,'GPU_execution':False,'formal_content':337,'navigation':7,'new_formal_pages':0,'family_complete':False,'whole_book_complete':False,'public_release':False,'new_inference_APIs':0,'weights_downloaded':0,'dependencies_installed':0,'new_agents':0,'fees':0,'new_Datawhale_credit':0,'new_browser_preview':False,'old_Chrome_blank_page_closure':'unknown after prior tool removal','preservation':rec(D/'preservation-check.json'),'evidence':{p.name:rec(p) for p in [D/'counts.json',D/'lab-file-index.json',D/'final-draft-source-lock.json',D/'visual-review.json',D/'package-workflow-check.json',D/'local-tensor-index.json']},'limitations':'All 18 main diagnostic outputs remain quality failures after six updates. Tensor-container root-name differences are verified separately from exact payload/tensor/PNG recovery; corrupted raw input parser failures remain in denominator. No OS sandbox claim.','next':'preserve-edits-recovery-v1/adoption-next.md: four formal image pages/two interactions and reading QA; continue all other approved families, multimodal, Datawhale and final public acceptance.'}
save(R/'research/preserve-edits-recovery-acceptance-v1.json',accept)
note=f'''
> **最新续作定位（Lab151完整CPU流程完成）**：2026-10-24，Goal active，父{parent[:8]}。视图隔离、三组6与2+4完整状态（254/257/257张量）、13生成恢复/29坏生成状态、15文件评分及实际读取已接。18主要请求质量各项全0；详reading/preserve-edits-recovery-v1.md与preserve-edits-recovery-acceptance-v1.json。
>
> **实际范围与直接下一**：本地825、包外793个Editor入口，重复合计72更新/144backward，最长仍6步；full-cache差低于1e-6且PNG同。5223成员18001160B包外fresh流程通过，33生成状态/读日志、七评分、两图同。按preserve-edits-recovery-v1/adoption-next.md接图像模型/两带读/Lab151四正式页及两交互；完整3000步三种子/GPU仅设计，正式337+7未变。
>
> **保持与边界**：2920旧缓存/65历史/27锁/六旧Lab与4637核心成员/240正式源/78旧张量保持；Lab151三份说明有before。新3来源仅部分阅读；225本地/184包外pt文件（含损坏反例）仅本地。生成容器根名、坏pt解析、HTML403记录保留；旧试听/审阅授权不扩，0GPU/API/下载权重/安装/新代理/费用/Datawhale信用。无新browser/preview，旧Chrome空白页关闭未知；全部家族/多模态/17方向/阅读/公开验收继续，私有备份，未complete。
>

'''
changes={}
for name,addition in [('HANDOFF.md',note),('research/first-edition-remaining-20261021.md','\n> 2026-10-24续更：Lab151三组真实6步/完整恢复、神经生成与链式条件、15文件评分/读隔离/完整包外通过；18请求质量全0，正式337+7。下一preserve-edits-recovery-v1/adoption-next.md接图像四正式页两交互与本地验收，再所有既定家族/多模态/Datawhale/17方向/整书验收公开。完整学习/GPU仍设计，Goal active、私有备份。\n\n')]:
    p=R/name;before=p.read_bytes();i=before.index(b'\n')+1;addition=addition.encode('utf8');p.write_bytes(before[:i]+addition+before[i:]);assert p.read_bytes().replace(addition,b'',1)==before
    changes[name]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'reversible_addition':True}
p=R/'research/implementation-log.md';before=p.read_bytes();addition=('\n\n## 2026-10-24 Lab151完整CPU训练生成恢复\n'+note).encode('utf8').rstrip(b'\r\n')+b'\n';p.write_bytes(before+addition);assert p.read_bytes()[:-len(addition)]==before
changes[p.relative_to(R).as_posix()]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'append_only':True}
p=R/'.gitignore';before=(D/'before/.gitignore').read_bytes();assert p.read_bytes()==before+b'labs/151-preserve-edits/**/*.pt*\n';changes['.gitignore']={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'exact_Lab151_append':True}
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode('utf8');decoder=json.JSONDecoder();start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));family,n=decoder.raw_decode(s[start:]);end=start+n;part=s[start:end];expected=copy.deepcopy(family)
a=part.rfind('{',0,part.index('"name": "图像生成"'));entry,z=decoder.raw_decode(part[a:]);b=a+z;new=copy.deepcopy(entry)
new.update(state='source_and_Lab151_CPU_workflow_done_formal_image_pages_pending',next='按preserve-edits-recovery-v1/adoption-next.md接模型/两带读/Lab151四正式页与两交互，继续全部既定范围；质量全0不改写为学会编辑。',reading='reading/preserve-edits-recovery-v1.md',acceptance='preserve-edits-recovery-acceptance-v1.json',manifest='manifests/preserve-edits-recovery-v1.json',experiment_full_design_complete=True,experiment_implemented=True,original_lab_runtime={'lab':151,'path':'labs/151-preserve-edits','logical_updates_per_arm':6,'training_resume':'6_equals_2_plus_4_complete_payload','generation_resume_cases':13,'generation_bad_states':29,'file_score_checks':15,'primary_requests':18,'primary_strict_success':0,'package_members':5223,'full_learning_GPU':'design_only','formal_integration':False},new_neural_calls=1618,new_neural_calls_scope='Original Editor top-level entry calls across local and fresh outside verification, including 32 preliminary generation calls; not training steps or upstream pretrained-model calls.',upstream_source_component_forwards=15,formal_integration=False)
new['original_lab_core']['training_and_recovery_pending']=False
new['original_lab_core']['state']='historical_core_counts_runtime_now_verified'
part=part[:a]+json.dumps(new,ensure_ascii=False,indent=2).replace('\n','\n        ')+part[b:];expected['entries']=[new if x.get('name')=='图像生成' else x for x in expected['entries']]
updates={'state':'language_and_OCR_formal_done_image_CPU_workflow_done_formal_and_remaining_multimodal_pending','next':'完成混元图像四正式页/两交互与阅读验收，继续其他多模态/家族、Datawhale逐篇阅读、17方向及整书验收公开。','last_checked':'2026-10-24','reading_records':family['reading_records']+['reading/preserve-edits-recovery-v1.md']}
for key,value in updates.items():
    m=re.search(r'(?m)^      "'+re.escape(key)+r'": ',part);assert m,key;pos=m.end();_,length=decoder.raw_decode(part[pos:]);part=part[:pos]+json.dumps(value,ensure_ascii=False,indent=2).replace('\n','\n      ')+part[pos+length:];expected[key]=value
assert json.loads(part)==expected
new_s=s[:start]+part+s[end:];expected_all=copy.deepcopy(json.loads(s));expected_all['families']=[expected if x['family']=='混元 Hunyuan' else x for x in expected_all['families']];assert json.loads(new_s)==expected_all
assert new_s[:start]==s[:start] and new_s[start+len(part):]==s[end:];p.write_bytes(new_s.encode('utf8'))
changes['research/model-source-inbox.json']={'before_sha256':hashlib.sha256(s.encode('utf8')).hexdigest(),'after_sha256':rec(p)['sha256'],'outside_family_bytes_unchanged':True,'other_entries_semantically_unchanged':True}
save(D/'maintenance-preservation.json',{'passed':True,'changes':changes,'Lab151_document_before_mapping':pres['core_lab_document_changes_with_before_sha']})
print({'bounded_CPU_workflow_complete':True,'lab_non_tensor_files':len(files),'source_lock_files':len(locked),**counts,'goal':'active','formal_content':337,'navigation':7})
