from pathlib import Path
import json,hashlib,subprocess,copy,importlib.metadata
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for label in ['acquire-v1','transformers-v1','geometry-v1','rope-v1','draft-v1','preservation-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
g=read(D/'geometry-contracts-v1.json');r=read(D/'rope-layout-v1.json');d=read(D/'draft-contracts-v1.json');pres=read(D/'preservation-check.json')
assert g['passed'] and r['passed'] and d['passed'] and pres['passed'];assert g['checks_count']==30 and len(r['rows'])==3 and len(d['checks'])==8
assert g['accounting']=={'patch_embed_calls':2,'patch_merger_calls':2,'autograd_calls':4,'optimizer_updates':0};assert d['accounting']['autograd_calls']==2 and d['accounting']['neural_target_or_draft_calls']==0
reading=R/'research/reading/hunyuan-ocr-code-files-v1.jsonl';rows=[json.loads(s) for s in reading.read_text(encoding='utf8').splitlines()];latest={x['path']:x for x in rows};assert len(rows)==22 and len(latest)==20 and sum(x['status'].startswith('full_') for x in latest.values())==19
for row in rows:assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
for row in g['selected_source_nodes']+r['source_methods']+d['selected_source_nodes']:assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
put(D/'runtime.json',{'versions':{k:importlib.metadata.version(k) for k in ['torch','transformers','tokenizers','numpy']},'dependency_changes':False,'CPU_only':True,'full_model_loading':False,'selected_methods_and_tiny_components_only':True})
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];assert len(cache)==39;put(D/'cache-file-index.json',cache)
locks=[R/'research/reading/hunyuan-ocr-code-v1.md',reading]+[D/name for name in ['adoption-contract.md','adoption-next.md','geometry-contracts-v1.json','rope-layout-v1.json','draft-contracts-v1.json','check-geometry.py','check-rope-layout.py','check-draft-contracts.py','runtime.json']]
assert len(locks)==11;put(D/'final-draft-source-lock.json',[rec(p) for p in locks])
put(R/'research/manifests/hunyuan-ocr-code-v1.json',{'date':'2026-10-24','parent_commit':parent,'repositories':{'Tencent-Hunyuan/HunyuanOCR':'1ef4179e53cf860f7e6fd8276a292e5d05b3e927','tencent/HunyuanOCR':'47644ecc4fc854efa4f505155158831f36773ee4','huggingface/transformers':'50e35cc0ca18ec19b80653690de553e6decf74f5'},'acquisition':[rec(D/p) for p in ['acquisition-v1.json','acquisition-transformers.json','transformers-list-acquisition.json']],'cache_index':rec(D/'cache-file-index.json'),'source_reading':rec(reading),'reading_events':22,'unique_files_read':20,'full_files':19,'partial_files':1,'snapshots_unread_without_explicit_record':True,'new_paper_or_Datawhale_credit':0,'license':'Original research drivers/notes; upstream methods extracted by AST only at runtime from ignored snapshots. Apache-2.0 headers and Tencent community identity retained in source metadata; no upstream code/weights/images redistributed.'})
accept={'date':'2026-10-24','parent_commit':parent,'passed':True,'scope':'Reviewed source mechanisms and limited CPU diagnostics only; not full OCR/toolkit or formal-page acceptance','goal':'active','geometry_checks':30,'rope_layout_cases':3,'draft_checks':8,'draft_qk_pairs':816,'full_files_read':19,'partial_files_read':1,'reading_events':22,'cache_files':39,'CPU_execution':{'top_level_tiny_patch_embedding_calls':2,'top_level_tiny_merger_calls':2,'autograd_calls':6,'source_driver_with_transparent_fixture_calls':2,'actual_neural_target_or_draft_calls':0,'full_model_calls':0,'optimizer_updates':0},'notable_limits':['Selected AST methods and constructor backends/config shims; not full new HF installation','Flex predicate enumeration rather than GPU kernel','Native-vs-legacy RoPE discrepancy retained; full model quality impact unknown','Full launchers, inference recovery/acceptance, reward mechanisms and complete Lab150 design still pending'],'formal_content':333,'navigation':7,'preservation':pres,'model_weight_downloads':0,'dependency_installs':0,'GPU_runs':0,'inference_API_calls':0,'new_agents':0,'incurred_cloud_GPU_fees':0,'new_Datawhale_credit':0,'browser_or_preview_started':False,'old_authorizations_extended':False,'public_release':False,'next':'hunyuan-ocr-code-v1/adoption-next.md'}
put(R/'research/hunyuan-ocr-code-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
notice='''> **最新续作定位（OCR图像/位置/草稿源码与CPU合同完成）**：2026-10-24，Goal active，父580efe5d。19完整文件/1部分、30几何打包/3RoPE对照/8草稿合同；详reading/hunyuan-ocr-code-v1.md与hunyuan-ocr-code-acceptance-v1.json。正式333+7保持，Lab150尚无完整设计/代码。
>
> **采用与下一**：max_pixels覆盖/4096²占位16514、行主序与学习压缩已核；原生/旧RoPE空间轴不等价，batch图序号及packed路径差异保留。真实小组件4次/求导6次/0更新，2driver用透明替身，不称神经草稿运行。按hunyuan-ocr-code-v1/adoption-next.md补必要评分/后处理→候选正文/Lab150完整设计与实现；不以修完上游全工具链为前提。
>
> **保持**：2714旧缓存/65历史/五Lab/20候选锁/145正式源/51张量未改，新39缓存与11文件锁。0GPU/推理API/权重/安装/新代理/费用；旧听核审阅不扩，无browser/preview。其他多模态/家族/Datawhale/整书验收公开继续，私有备份，未complete。
>

'''
p=R/'HANDOFF.md';b=p.read_bytes();i=b.index(b'\n')+1;p.write_bytes(b[:i]+b'\n'+notice.encode()+b[i:])
p=R/'research/first-edition-remaining-20261021.md';b=p.read_bytes();i=b.index(b'\n')+1;p.write_bytes(b[:i]+b'\n'+('> 2026-10-24续更：OCR19完整源码/配置与1部分、30几何/3RoPE/8草稿CPU合同完成，4顶层小组件/6求导/0更新；评分/后处理、候选正文与Lab150完整设计/实现待续。正式333+7保持，按hunyuan-ocr-code-v1/adoption-next.md；全部既定家族/阅读/验收公开范围不缩，Goal active、私有备份。\n\n').encode()+b[i:])
p=R/'research/implementation-log.md';p.write_bytes(p.read_bytes()+('\n\n## 2026-10-24 OCR图像位置与并行草稿采用合同\n\n父580efe5d；OCR1ef4179e/HF47644ecc/Transformers50e35cc0固定核读，19完整/1部分、22事件。30几何打包、3RoPE布局、8草稿构造/损失合同通过；空间RoPE版本差异、批图序号、packed截断/掩码与入口未匹配保留。4顶层小组件/6求导/0更新，2driver用透明替身，非完整模型/服务。详reading/hunyuan-ocr-code-v1.md和验收JSON。2714旧缓存、65历史、五Lab、20候选锁、145正式源、51张量保持，新39缓存/11文件锁。正式333+7，Lab150尚无完整设计/实现；下一必要评分/后处理→正文和原创实验，再所有既定多模态/家族/Datawhale/验收公开。0GPU/推理API/权重/安装/新代理/费用，无browser/preview，旧听核/审阅不扩。Goal active，持续私有push。\n').encode())
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode('utf8');dec=json.JSONDecoder();loc=s.index('"family": "混元 Hunyuan"');start=s.rfind('{',0,loc);old,used=dec.raw_decode(s[start:]);end=start+used;part=s[start:end];entry=copy.deepcopy(next(x for x in old['entries'] if x['name']=='视觉理解与OCR'))
entry.update(state='primary_read_geometry_rope_draft_scoped_contracts_done_reward_design_formal_pending',primary_reading='reading/hunyuan-vision-ocr-primary-v1.md',reading='reading/hunyuan-ocr-code-v1.md',acceptance='hunyuan-ocr-code-acceptance-v1.json',next='按hunyuan-ocr-code-v1/adoption-next.md补必要评分/后处理，完成候选正文与Lab150完整设计/实现，不等上游全部框架修复。',code_revision='50e35cc0ca18ec19b80653690de553e6decf74f5',source_files_full=19,source_files_partial=1,limited_CPU_contracts={'geometry':30,'rope':3,'draft':8},full_framework_compatibility_verified=False,new_tiny_component_calls=4,new_autograd_calls=6,new_optimizer_updates=0)
entry['HF']['reading']='four_base_processor_configs; draft_config_README_and_code; no_weights_or_model_execution'
entry['sources'][1]['adoption_reading']='scoped_image_geometry_positions_and_draft_code; full_runtime_and_reward_adoption_pending'
loc=part.index('"name": "视觉理解与OCR"');a=part.rfind('{',0,loc);_,used=dec.raw_decode(part[a:]);b=a+used;nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,n):
    ls=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return ls[0]+''.join(nl+' '*n+x for x in ls[1:])
part=part[:a]+fmt(entry,8)+part[b:]
for key,value in [('state','language_formal_scopes_done_vision_OCR_geometry_draft_contracts_done_remaining'),('next','先完成视觉/OCR必要评分与原创设计/实验/正文，再其他多模态、其余家族、Datawhale和整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-ocr-code-v1.md','reading/hunyuan-ocr-code-files-v1.jsonl'])]:
    k=part.rindex('"'+key+'":');a=part.index(':',k)+1
    while part[a].isspace():a+=1
    _,used=dec.raw_decode(part[a:]);part=part[:a]+fmt(value,4)+part[a+used:]
updated=s[:start]+part+s[end:];new=json.loads(updated);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='视觉理解与OCR']==[x for x in old['entries'] if x['name']!='视觉理解与OCR']
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in json.loads(s)['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];p.write_bytes(updated.encode())
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
put(D/'maintenance-preservation.json',{'passed':True,'other_families_and_Hunyuan_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'log_append_only':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
put(D/'completion-state.json',{'goal':'active','parent_commit':parent,'batch_scope':'Image geometry/position and draft mechanism reading plus limited CPU contracts','formal_content':333,'navigation':7,'entire_book_complete':False,'Lab150_full_design_or_implementation':False,'next':'adoption-next.md','live_processes':[],'private_commit_and_push':'pending_at_creation_verify_terminal_separately'})
print({'passed':True,'read_full':19,'partial':1,'cache':39,'locks':11,'checks':[30,3,8],'formal':333,'goal':'active'})
