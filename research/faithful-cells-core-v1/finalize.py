from pathlib import Path
import json,hashlib,subprocess,copy,importlib.metadata,ast,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for name in ['data-v1','data-check-v2','model-v1','protocol-v1','targets-v1','estimates-v1','portable-v1','imports-v1','preservation-v1']:assert read(D/(name+'.status.json'))['exit_code']==0,name
assert read(D/'data-check-v1.status.json')['exit_code']==1
data=read(L/'data-v1/manifest.json');dc=read(L/'data-check-v2/result.json');m=read(L/'model-v1/result.json');t=read(L/'targets-v1/result.json');p=read(L/'protocol-v1/result.json');portable=read(D/'portable-verification-v1.json');package=read(D/'package-core-v1.json');pres=read(D/'preservation-check.json')
assert all(x['passed'] for x in [dc,m,t,p,portable,pres,read(D/'portable-imports.json')])
assert data['images']==3856 and data['tasks']==7712 and m['checks_count']==41 and t['checks_count']==8 and p['rejection_count']==20
assert package['members']==3891 and package['bytes']==4132696 and portable['byte_identical_files']==3872
assert rec(R/package['archive'])['sha256']==package['sha256']
records=[rec(f) for f in sorted(L.rglob('*')) if f.is_file()];assert len(records)==3891
for r in records:
    f=R/r['path']
    if f.suffix=='.py':ast.parse(f.read_text(encoding='utf8'))
    if f.suffix=='.json':read(f)
    if f.suffix=='.jsonl':
        for line in f.read_text(encoding='utf8').splitlines():json.loads(line)
    if f.suffix=='.md':
        for target in re.findall(r'\]\(([^)]+)\)',f.read_text(encoding='utf8')):
            if not target.startswith(('http:','https:','#')):assert (f.parent/target.split('#')[0]).exists(),target
    assert f.suffix not in ['.pt','.pth','.safetensors']
put(D/'lab-file-index.json',records)
for row in read(D/'source-core-v1/source-index.json'):assert rec(R/row['path'])['sha256']==row['sha256']
put(D/'runtime.json',{'Python':'3.13 runtime used via .venv-resolution','versions':{k:importlib.metadata.version(k) for k in ['torch','Pillow']},'dependency_installs':0,'CPU_only':True,'model_dtypes':['float64 equation/gradient checks','float32 actual training-image checks'],'model_weight_downloads':0})
locks=[R/'research/reading/faithful-cells-core-v1.md']+[D/n for n in ['adopted-design-v2.md','adoption-next.md','review-notes.md','visual-review-v1.json','package-core-v1.json','portable-verification-v1.json','portable-imports.json','runtime.json','lab-file-index.json','preservation-check.json']]
assert len(locks)==11;put(D/'final-draft-source-lock.json',[rec(f) for f in locks])
account={'target_attempts':44,'target_completed':38,'draft_attempts':12,'draft_completed':10,'nested_vision_attempts':18,'nested_vision_completed':16,'autograd_calls':10,'finite_difference_objectives':4,'optimizer_updates':0}
assert 2*(m['accounting']['model_completed']+t['accounting']['model_calls'])==account['target_completed']
assert 2*(m['accounting']['autograd_calls']+t['accounting']['autograd_calls'])==account['autograd_calls']
put(R/'research/manifests/faithful-cells-core-v1.json',{'date':'2026-10-24','parent_commit':parent,'adopted_design':rec(D/'adopted-design-v2.md'),'prior_research':'research/manifests/hunyuan-ocr-integration-v1.json','original_lab_index':rec(D/'lab-file-index.json'),'source_snapshots':['source-data-v1','source-model-v1','source-core-v1'],'archive':rec(R/package['archive']),'reading_credit':{'upstream_files':0,'papers':0,'Datawhale':0},'license':'Original Lab150 code, glyphs, data and notes: project CC BY-NC-SA4.0. No upstream source, font, tokenizer or model weights redistributed.'})
put(R/'research/faithful-cells-core-acceptance-v1.json',{'date':'2026-10-24','parent_commit':parent,'passed':True,'scope':'Original Lab150 data and model/draft core only; full training/generation/quality/formal acceptance pending','goal':'active','data':{'worlds':512,'images':3856,'tasks':7712,'PNG_bytes':1735288,'independent_pixel_checks':3856,'independent_answer_checks':7712,'changed_images_one_cell':3200},'visual_review':{'glyphs':36,'sample_cards':27,'artifacts':2},'model_checks':41,'target_checks':8,'protocol_roundtrips':7712,'protocol_rejections':20,'parameters':m['parameters'],'accounting_including_portable_repeat':account,'portable':{'archive_members':3891,'bytes':4132696,'CLI_commands':7,'successes':6,'expected_overwrite_refusal':1,'additional_import_probe':1,'identical_artifacts':3872},'actual_failure_preserved':'data-check-v1 started before original generation terminal; missing manifest; no generator restart; data-check-v2 passed after original exit0','old_preservation':pres,'new_lab_files':3891,'new_local_tensor_files':0,'formal_content':333,'navigation':7,'complete_training_or_generation':False,'quality_or_speed_claim':False,'new_upstream_reading_credit':0,'GPU_runs':0,'inference_API_calls':0,'new_agents':0,'weight_downloads':0,'dependency_installs':0,'cloud_GPU_fees':0,'browser_or_preview_started':False,'old_authorizations_extended':False,'public_release':False,'next':'faithful-cells-core-v1/adoption-next.md'})
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
notice='''> **最新续作定位（Lab150原创数据与模型核心完成）**：2026-10-24，Goal active，父9a85279c。labs/150-faithful-cells采用data-v1/source-core-v1；512世界/3856图/7712任务、独立像素/答案核验、36字形/27样例目视。目标200768+草稿82432参数，41模型/8目标/7712协议往返通过。详reading/faithful-cells-core-v1.md与faithful-cells-core-acceptance-v1.json；正式333+7不变。
>
> **运行与直接下一**：3891成员4132696B核心包外6成功+1覆盖拒绝/另8模块导入核，3872产物同字节。含包外目标38/草稿10完成、10求导/4差分目标、0更新。按faithful-cells-core-v1/adoption-next.md接完整训练6与2+4、目标/草稿生成0/1/7与跨请求恢复、独立评分/读隔离/完整包外，再四正式页/两交互。核心不等于训练、质量或加速成绩。
>
> **保持与失败**：首次data-check在生成未终态时误启动，缺manifest失败保留；等原session11659 exit0后v2通过，未重启。2760缓存/65历史/五旧Lab/22候选锁/145正式源/51旧张量保持，新3891非张量Lab文件/11研究锁。0GPU/API/权重/安装/代理/费用/新阅读信用，无browser/preview；旧听核/审阅不扩。所有既定范围继续，私有备份，未complete。
>

'''
f=R/'HANDOFF.md';b=f.read_bytes();i=b.index(b'\n')+1;f.write_bytes(b[:i]+b'\n'+notice.encode()+b[i:])
f=R/'research/first-edition-remaining-20261021.md';b=f.read_bytes();i=b.index(b'\n')+1;f.write_bytes(b[:i]+b'\n'+('> 2026-10-24续更：Lab150原创核心/3856图7712任务、41模型/8目标/全部协议与3891成员核心包外完成；0更新/质量成绩，完整训练生成恢复与四正式页待续。正式333+7；按faithful-cells-core-v1/adoption-next.md直接接完整CPU流程，再所有既定多模态/家族/Datawhale/整书验收公开。Goal active、私有备份。\n\n').encode()+b[i:])
f=R/'research/implementation-log.md';f.write_bytes(f.read_bytes()+('\n\n## 2026-10-24 Lab150原创数据与视觉草稿核心\n\n父9a85279c；labs/150-faithful-cells数据、独立oracle、字节协议、H32视觉/合并/H64四层目标与两层草稿核心完成。3856图7712任务逐像素/答案核，36字形27样例实看；41模型/8目标/7712往返20拒绝，目标200768+草稿82432参数。核心3891成员4132696B包外6成功1覆盖拒绝、8模块导入核、3872产物同字节；含重复目标38/草稿10完成、10求导/4差分目标/0更新。最初data-check提前启动缺manifest失败保留，原生成未重启，终态后v2通过。详reading/faithful-cells-core-v1.md。旧2760缓存/65历史/五Lab/22候选锁/145正式源/51张量保持，新3891Lab文件/11研究锁。正式333+7，下一完整训练6与2+4/生成恢复/独立评分读隔离/完整包外→四正式页，再全部既定范围。无GPU/API/权重/安装/新代理/费用/新阅读信用/browser/preview；Goal active，私有push，未complete。\n').encode())
f=R/'research/model-source-inbox.json';s=f.read_bytes().decode('utf8');dec=json.JSONDecoder();loc=s.index('"family": "混元 Hunyuan"');start=s.rfind('{',0,loc);old,used=dec.raw_decode(s[start:]);end=start+used;part=s[start:end]
entry=copy.deepcopy(next(x for x in old['entries'] if x['name']=='视觉理解与OCR'))
entry.update(state='primary_adopted_candidates_design_and_Lab150_core_done_full_runtime_formal_pending',reading='reading/faithful-cells-core-v1.md',integration_reading='reading/hunyuan-ocr-integration-v1.md',acceptance='faithful-cells-core-acceptance-v1.json',next='按faithful-cells-core-v1/adoption-next.md接完整训练/生成恢复/独立评分与读隔离/完整包外，再四正式页。',Lab150_implemented='data_protocol_model_draft_core_only',Lab150_path='labs/150-faithful-cells',Lab150_data={'worlds':512,'images':3856,'tasks':7712},Lab150_parameters={'target':200768,'draft':82432},Lab150_full_training_generation=False,new_tiny_component_calls=16,new_autograd_calls=10,new_optimizer_updates=0,new_call_accounting_scope='current_batch_including_portable_repeat; tiny_component_calls_are_nested_vision',Lab150_accounting=account)
loc=part.index('"name": "视觉理解与OCR"');a=part.rfind('{',0,loc);_,used=dec.raw_decode(part[a:]);b=a+used;nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,n):
    ls=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return ls[0]+''.join(nl+' '*n+x for x in ls[1:])
part=part[:a]+fmt(entry,8)+part[b:]
for key,value in [('state','language_formal_scopes_done_vision_OCR_Lab150_core_done_remaining'),('next','完成Lab150完整CPU流程与四正式页，再其他多模态、全部既定家族、Datawhale及整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/faithful-cells-core-v1.md'])]:
    k=part.rindex('"'+key+'":');a=part.index(':',k)+1
    while part[a].isspace():a+=1
    _,used=dec.raw_decode(part[a:]);part=part[:a]+fmt(value,4)+part[a+used:]
updated=s[:start]+part+s[end:];new=json.loads(updated);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='视觉理解与OCR']==[x for x in old['entries'] if x['name']!='视觉理解与OCR']
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in json.loads(s)['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];f.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'other_families_and_Hunyuan_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'log_append_only':(R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes()),'files':[{'before':rec(D/'before'/f),'after':rec(R/f)} for f in maintenance]})
put(D/'completion-state.json',{'goal':'active','parent_commit':parent,'formal_content':333,'navigation':7,'entire_book_complete':False,'Lab150_core_implemented':True,'Lab150_full_training_generation':False,'next':'adoption-next.md','live_processes':[],'private_commit_and_push':'pending_at_creation_verify_terminal_separately'})
print({'passed':True,'lab_files':len(records),'locks':11,'model_checks':41,'target_checks':8,'portable_members':3891,'goal':'active'})
