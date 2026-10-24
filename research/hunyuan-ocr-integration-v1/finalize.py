from pathlib import Path
import json,hashlib,subprocess,copy,importlib.metadata
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-integration-v1'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for label in ['acquire-v1','rewards-v1','loss-v1','reading-v1','design-v1','candidates-v1','preservation-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
reward=read(D/'reward-contracts-v1.json');loss=read(D/'loss-denominator-v1.json');design=read(D/'design-preflight-v1.json');candidates=read(D/'candidate-check-v1.json');pres=read(D/'preservation-check.json')
assert all(x['passed'] for x in [reward,loss,design,candidates,pres])
assert [reward['checks_count'],loss['checks_count'],design['checks_count']]==[32,12,19]
assert loss['accounting']=={'autograd_calls':1,'neural_calls':0,'optimizer_updates':0,'real_GPU_or_DDP':False}
assert candidates['strict_display_formulas']==7 and candidates['local_links']==20 and len(candidates['files'])==4
reading=R/'research/reading/hunyuan-ocr-integration-files-v1.jsonl';rows=[json.loads(s) for s in reading.read_text(encoding='utf8').splitlines()]
assert len(rows)==13 and len({x['path'] for x in rows})==13 and sum(x['status']=='full_text_read' for x in rows)==10
for row in rows+reward['selected_sources']+loss['sources']+candidates['files']+[design['design']]:assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
put(D/'runtime.json',{'versions':{k:importlib.metadata.version(k) for k in ['torch','transformers','tokenizers','numpy']},'dependency_changes':False,'CPU_only':True,'full_framework_or_model_loading':False,'selected_AST_functions_and_scalar_design_preflight_only':True})
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];assert len(cache)==7;put(D/'cache-file-index.json',cache)
locks=[R/'research/reading/hunyuan-ocr-integration-v1.md',reading]+[D/name for name in ['model-candidate.md','paper-ocr10-candidate.md','paper-ocr15-candidate.md','experiment-design.md','review-notes.md','adoption-next.md','reward-contracts-v1.json','loss-denominator-v1.json','design-preflight-v1.json','candidate-check-v1.json','check-rewards.py','check-loss-denominator.py','check-design.py','check-candidates.mjs','runtime.json']]
assert len(locks)==17;put(D/'final-draft-source-lock.json',[rec(p) for p in locks])
put(R/'research/manifests/hunyuan-ocr-integration-v1.json',{'date':'2026-10-24','parent_commit':parent,'repositories':{'Tencent-Hunyuan/HunyuanOCR':'1ef4179e53cf860f7e6fd8276a292e5d05b3e927','pspdada/verl-HYOCR':'24a15dab4813ce4962b43144b20da2a0a54254f5'},'prior_primary_evidence':'research/manifests/hunyuan-vision-ocr-primary-v1.json','prior_code_evidence':'research/manifests/hunyuan-ocr-code-v1.json','acquisition':[rec(D/p) for p in ['acquisition-initial.json','acquisition-verl.json']],'cache_index':rec(D/'cache-file-index.json'),'source_reading':rec(reading),'reading_events':13,'unique_files_read':13,'full_files':10,'partial_files':3,'new_cache_files':7,'new_cached_files_read_fully_or_partly':5,'unread_cached_documents':['ocr/train_verl/ADAPTATION_en.md'],'metadata_only':['verl/head.json'],'snapshots_unread_without_explicit_record':True,'new_paper_or_Datawhale_credit':0,'license':'Original candidate prose, design and diagnostics. Upstream methods selected from ignored fixed snapshots at runtime, no copied source or weights redistribution. Preserve Tencent community and upstream file-specific Apache-2.0 identity through source manifests.'})
accept={'date':'2026-10-24','parent_commit':parent,'passed':True,'scope':'Adopted source reading, limited CPU rules/loss diagnostics, three candidate chapters and complete original Lab150 design; not implementation or formal-page acceptance','goal':'active','rule_checks':32,'loss_checks':12,'design_checks':19,'protocol_kind_templates':729,'discrete_three_step_paths':64,'scalar_resume_cases':192,'candidate_chapters':3,'candidate_answers':18,'strict_display_formulas':7,'local_candidate_links':20,'Lab150_design_version':2,'Lab150_implemented':False,'full_files_read':10,'partial_files_read':3,'reading_events':13,'new_cache_files':7,'CPU_execution':{'neural_calls':0,'autograd_calls':1,'optimizer_updates':0,'TEDS_backend_runs':0,'full_model_or_framework_runs':0,'DDP_runs':0},'limits':['Only reviewed AST definitions; judge/stream/metrics use transparent fixtures','Published IS helper plus default vanilla loss composition differs from paper denominator; full actor/KL chain not executed','Scalar probability/resume preflight is not actual neural KV, image generation or Lab150 checkpoint verification','Candidate prose has author self-review, no new independent subagent review','Full Lab150 implementation, formal integration and complete book acceptance remain'],'formal_content':333,'navigation':7,'preservation':pres,'model_weight_downloads':0,'dependency_installs':0,'GPU_runs':0,'inference_API_calls':0,'new_agents':0,'incurred_cloud_GPU_fees':0,'new_paper_credit':0,'new_Datawhale_credit':0,'browser_or_preview_started':False,'old_authorizations_extended':False,'public_release':False,'next':'hunyuan-ocr-integration-v1/adoption-next.md'}
put(R/'research/hunyuan-ocr-integration-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
notice='''> **最新续作定位（OCR采用核查、三候选与Lab150完整设计完成）**：2026-10-24，Goal active，父0e5e919f。10完整/3部分源码、32规则/12损失/19设计预检通过；模型与两带读各8节6题，Lab150完整设计v2已成。详reading/hunyuan-ocr-integration-v1.md与hunyuan-ocr-integration-acceptance-v1.json。正式333+7保持，Lab150尚未实现/训练。
>
> **直接下一**：按hunyuan-ocr-integration-v1/adoption-next.md实现Lab150原创字形/卡片/独立oracle、小模型与完整CPU训练生成恢复，再四正式页/两交互/下载验收。设计修正合并消融1024预算、独立mask、pending与规范随机状态；729协议模板/64离散路径/192标量恢复不是神经KV实跑。
>
> **证据与保持**：IS分母−4.875对论文−6.5、归一化小数点等边界保留；1求导/0神经与更新。2753旧缓存/65历史/五Lab/21候选锁/145正式源/51张量保持，新7缓存与17文件锁。0GPU/推理API/权重/安装/新代理/费用，无browser/preview；旧听核/审阅不扩。其余多模态/家族/Datawhale/整书验收公开继续，私有备份，未complete。
>

'''
p=R/'HANDOFF.md';b=p.read_bytes();i=b.index(b'\n')+1;p.write_bytes(b[:i]+b'\n'+notice.encode()+b[i:])
p=R/'research/first-edition-remaining-20261021.md';b=p.read_bytes();i=b.index(b'\n')+1;p.write_bytes(b[:i]+b'\n'+('> 2026-10-24续更：OCR评分/后处理采用核查和三候选、Lab150完整设计v2完成；10完整/3部分、32规则/12损失/19设计预检，1求导/0神经更新。正式333+7不变，直接按hunyuan-ocr-integration-v1/adoption-next.md实现原创Lab150核心与完整CPU流程，再四正式页。所有既定家族/阅读/验收公开范围不缩，Goal active、私有备份。\n\n').encode()+b[i:])
p=R/'research/implementation-log.md';p.write_bytes(p.read_bytes()+('\n\n## 2026-10-24 OCR评分、三候选与Lab150完整设计\n\n父0e5e919f；OCR1ef4179e/verl24a15dab固定采用源10完整/3部分、13事件。32规则/12损失通过，1求导/0神经更新；IS零权重仍进默认分母、句点快捷归一化、清理字符与表体边界如实保留。模型/OCR1.0/OCR1.5三候选各8节6题，完整设计v2；19预检含729类型协议模板/64离散路径/192标量恢复，7公式/20链接，不是Lab150神经或数据实跑。详reading/hunyuan-ocr-integration-v1.md与验收JSON。2753旧缓存、65历史、五Lab、21候选锁、145正式源、51张量保持，新7缓存/17文件锁。正式333+7，Lab150实现/训练/正式接入仍待；下一直接原创核心及完整CPU恢复评分包外，再其余既定多模态/家族/Datawhale/整书验收公开。0GPU/推理API/权重/安装/新代理/费用，无browser/preview，旧听核/审阅不扩。Goal active，持续私有push。\n').encode())
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode('utf8');dec=json.JSONDecoder();loc=s.index('"family": "混元 Hunyuan"');start=s.rfind('{',0,loc);old,used=dec.raw_decode(s[start:]);end=start+used;part=s[start:end];entry=copy.deepcopy(next(x for x in old['entries'] if x['name']=='视觉理解与OCR'))
entry.update(state='primary_geometry_draft_reward_candidates_full_design_done_lab_implementation_formal_pending',reading='reading/hunyuan-ocr-integration-v1.md',code_reading='reading/hunyuan-ocr-code-v1.md',acceptance='hunyuan-ocr-integration-acceptance-v1.json',next='按hunyuan-ocr-integration-v1/adoption-next.md直接实现Lab150原创核心/完整CPU流程，随后四正式页与交互下载验收。',integration_revision='24a15dab4813ce4962b43144b20da2a0a54254f5',source_files_full=10,source_files_partial=3,source_reading_count_scope='current_integration_batch_only',limited_CPU_contracts={'rules':32,'loss':12,'design':19},candidate_chapters=3,candidate_answers=18,Lab150_full_design='hunyuan-ocr-integration-v1/experiment-design.md',Lab150_design_version=2,Lab150_implemented=False,full_framework_compatibility_verified=False,new_tiny_component_calls=0,new_autograd_calls=1,new_optimizer_updates=0)
entry['sources'][1]['adoption_reading']='adopted_geometry_positions_draft_reward_postprocessing_scoped_done; full_runtime_not_verified'
loc=part.index('"name": "视觉理解与OCR"');a=part.rfind('{',0,loc);_,used=dec.raw_decode(part[a:]);b=a+used;nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,n):
    ls=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return ls[0]+''.join(nl+' '*n+x for x in ls[1:])
part=part[:a]+fmt(entry,8)+part[b:]
for key,value in [('state','language_formal_scopes_done_vision_OCR_candidates_full_design_done_remaining'),('next','直接实施原创Lab150与正式集成，再其他多模态、其余家族、Datawhale和整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-ocr-integration-v1.md','reading/hunyuan-ocr-integration-files-v1.jsonl'])]:
    k=part.rindex('"'+key+'":');a=part.index(':',k)+1
    while part[a].isspace():a+=1
    _,used=dec.raw_decode(part[a:]);part=part[:a]+fmt(value,4)+part[a+used:]
updated=s[:start]+part+s[end:];new=json.loads(updated);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='视觉理解与OCR']==[x for x in old['entries'] if x['name']!='视觉理解与OCR']
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in json.loads(s)['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];p.write_bytes(updated.encode())
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
put(D/'maintenance-preservation.json',{'passed':True,'other_families_and_Hunyuan_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'log_append_only':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
put(D/'completion-state.json',{'goal':'active','parent_commit':parent,'batch_scope':'Adopted scoring/postprocessing and loss reading, three candidate chapters and full Lab150 design','formal_content':333,'navigation':7,'entire_book_complete':False,'Lab150_full_design':True,'Lab150_implementation':False,'next':'adoption-next.md','live_processes':[],'private_commit_and_push':'pending_at_creation_verify_terminal_separately'})
print({'passed':True,'read_full':10,'partial':3,'cache':7,'locks':17,'checks':[32,12,19],'candidates':3,'formal':333,'goal':'active'})
