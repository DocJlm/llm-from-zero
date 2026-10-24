from pathlib import Path
import json,hashlib,subprocess,copy,importlib.metadata,ast,re,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
statuses=list(D.glob('*.status.json'));assert statuses and all(read(p)['exit_code']==0 for p in statuses)
for p in ['target-check-v1','draft-check-v1','generation-check-v1','generation-rules-v1','scoring-check-v1','isolation-v1']:assert read(L/p/'result.json')['passed']
package=read(D/'package-v1.json');portable=read(D/'portable-verification-v1.json');pres=read(D/'preservation-check.json');account=read(D/'execution-accounting-v1.json')
assert portable['passed'] and pres['passed'] and package['members']==4009 and package['bytes']==4214926 and portable['identical_count']==58
assert portable['workflow']['command_count']==29 and rec(R/package['archive'])['sha256']==package['sha256']
for name in ['runtime-source-v1','runtime-source-v2']:
    for row in read(D/name/'source-index.json'):assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
files=[rec(p) for p in sorted(L.rglob('*')) if p.is_file() and '.pt' not in p.name and '__pycache__' not in p.parts];assert len(files)==4009
for row in files:
    p=R/row['path'];b=p.read_bytes()
    if p.suffix=='.py':ast.parse(b.decode('utf8'))
    if p.suffix=='.json':json.loads(b)
    if p.suffix=='.jsonl':
        for line in b.decode('utf8').splitlines():json.loads(line)
    if p.suffix=='.md':
        for target in re.findall(r'\]\(([^)]+)\)',b.decode('utf8')):
            if not target.startswith(('http:','https:','#')):assert (p.parent/target.split('#')[0]).exists(),target
put(D/'lab-file-index.json',files)
tensors=[rec(p) for p in sorted(L.rglob('*.pt'))];assert len(tensors)==27 and not list(L.rglob('*.tmp'))
names=[r['path'] for r in tensors];ignored=subprocess.run(['git','check-ignore','-z','--stdin'],cwd=R,input=('\0'.join(names)+'\0').encode(),capture_output=True);assert ignored.returncode==0 and {s.decode() for s in ignored.stdout.split(b'\0') if s}==set(names)
put(D/'local-tensor-index.json',{'files':tensors,'count':len(tensors),'excluded_from_Git_and_archive':True,'includes_own_bad_checkpoint_fixtures':True})
assert len(read(D/'portable-local-tensors-v1.json')['files'])==27
put(D/'runtime.json',{'python':sys.version.split()[0],'versions':{k:importlib.metadata.version(k) for k in ['torch','Pillow']},'device':'CPU','dtype':'float32','threads':1,'dependency_installs':0,'runtime_sources_unchanged_since_first_training':True,'GPU_or_full_learning':False})
locks=[R/'research/reading/faithful-cells-recovery-v1.md']+[D/n for n in ['adoption-next.md','review-notes.md','execution-accounting-v1.json','runtime-source-v2/source-index.json','package-v1.json','portable-verification-v1.json','preservation-check.json','lab-file-index.json','local-tensor-index.json','portable-local-tensors-v1.json','runtime.json']]
assert len(locks)==12;put(D/'final-draft-source-lock.json',[rec(p) for p in locks])
put(R/'research/manifests/faithful-cells-recovery-v1.json',{'date':'2026-10-24','parent_commit':parent,'prior_core':'research/manifests/faithful-cells-core-v1.json','runtime_source_snapshot':rec(D/'runtime-source-v2/source-index.json'),'source_unchanged_since_training':True,'lab_index':rec(D/'lab-file-index.json'),'local_only_tensors':rec(D/'local-tensor-index.json'),'archive':rec(R/package['archive']),'new_upstream_files_read':0,'new_paper_credit':0,'new_Datawhale_credit':0,'license':'Original Lab150 runtime, checks, notes and generated outputs under project CC BY-NC-SA4.0; no upstream weights, fonts, tokenizers or code redistributed.'})
accept={'date':'2026-10-24','parent_commit':parent,'passed':True,'scope':'Complete CPU workflow implementation and short diagnostics, not full learning/GPU/formal-site acceptance','goal':'active','target_training_payload_tensors':347,'draft_training_payload_tensors':201,'six_vs_two_plus_four_payload_exact':True,'training_bad_states':[26,27],'generation_bad_states':24,'greedy_requests':24,'greedy_tokens':3072,'AR_and_draft_outputs_exact':True,'random_requests':2,'random_pause_points':[0,1,7,13],'active_prefix_float_tolerance':5e-6,'observed_active_prefix_max_difference':0.,'transparent_fixture_generation_rule_checks':5,'scoring_controls':26,'actual_data_read_audits':23,'negative_file_open_probes':3,'actual_quality':{'requests':24,'protocol_ok':0,'card_correct':0,'cell_correct':0,'worlds':1,'quality_interval':None},'execution_accounting':account['combined'],'longest_target_or_draft_training_steps':6,'portable':{'members':4009,'bytes':4214926,'commands':29,'successes':28,'expected_overwrite_refusal':1,'identical_artifacts':58,'module_origins_checked':9},'old_preservation':pres,'new_Lab_index_files':4009,'new_local_tensors':27,'external_portable_tensors':27,'formal_content':333,'navigation':7,'full_learning_executed':False,'GPU_runs':0,'inference_API_calls':0,'new_agents':0,'weights_downloaded':0,'dependency_installs':0,'cloud_GPU_fees':0,'new_reading_credit':0,'browser_or_preview_started':False,'old_authorizations_extended':False,'public_release':False,'next':'faithful-cells-recovery-v1/adoption-next.md'}
put(R/'research/faithful-cells-recovery-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','.gitignore']
for name in maintenance[:-1]:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
assert (R/'.gitignore').read_bytes()==(D/'before/.gitignore').read_bytes()+b'labs/150-faithful-cells/**/*.pt*\n'
notice='''> **最新续作定位（Lab150完整CPU流程完成）**：2026-10-24，Goal active，父4c8d6dd2。采用data-v1/runtime-source-v2：目标/草稿训练、完整状态、普通/草稿生成恢复、独立评分与实际读审计已接。6与2+4完整payload精确（347/201张量），训练坏状态26/27、生成24；详reading/faithful-cells-recovery-v1.md与faithful-cells-recovery-acceptance-v1.json。正式333+7保持。
>
> **实际范围与直接下一**：24请求3072词元AR/草稿逐字同，质量三项全0；随机0/1/7/跨请求13恢复同输出，活跃前缀容差5e-6、实差0。4009成员4214926B包外29命令（28成功1覆盖拒绝）、58产物同字节/9模块来源；23读日志/3越界探针。按faithful-cells-recovery-v1/adoption-next.md接四正式页/两交互/下载与本地验收，再所有既定范围。
>
> **保持与计数**：目标13180/草稿6418完成、视觉246嵌套；48backward/48分散更新，最长6步，无完整学习/加速成绩。旧2760缓存/65历史/五Lab/23锁/145正式源/51张量保持，Lab150旧3889文件不变、2说明有before；新4009非张量/27本地张量，包外27张量，12研究锁。bootstrap初次误报自身未跟踪已保留修复。0GPU/API/权重/安装/新代理/费用/阅读信用，无browser/preview，旧B/审阅不扩；私有备份，未complete。
>

'''
p=R/'HANDOFF.md';b=p.read_bytes();i=b.index(b'\n')+1;p.write_bytes(b[:i]+b'\n'+notice.encode()+b[i:])
p=R/'research/first-edition-remaining-20261021.md';b=p.read_bytes();i=b.index(b'\n')+1;p.write_bytes(b[:i]+b'\n'+('> 2026-10-24续更：Lab150完整CPU训练/生成恢复/独立评分/读隔离/包外通过，实际最长6步，24请求质量全0；正式333+7未变。下一按faithful-cells-recovery-v1/adoption-next.md接模型/两带读/Lab四正式页、两交互与下载阅读验收，再其余已批准多模态/家族/Datawhale/整书公开。Goal active、私有备份，不把CPU流程等同完整学习或全书完成。\n\n').encode()+b[i:])
p=R/'research/implementation-log.md';p.write_bytes(p.read_bytes()+('\n\n## 2026-10-24 Lab150完整CPU训练、恢复与评分\n\n父4c8d6dd2；data-v1/runtime-source-v2。目标/草稿6与2+4完整payload347/201张量精确；26/27训练坏状态、24生成坏状态拒绝，23读日志/3真实越界探针。24请求3072词元AR/草稿逐字同，质量全0；随机0/1/7/跨请求13同输出/采样，活跃前缀容差5e-6实差0；5透明替身分支单列。4009成员4214926B包外29命令28成功1预期拒绝，58产物同字节/9模块来源。含包外目标13180/草稿6418，视觉246嵌套；48backward/48分散更新，最长6，非完整学习/性能结论。bootstrap初次清洁判断含自身新目录而失败，写入前终止并保留源/记录后修。旧2760缓存/65历史/五Lab/23候选锁/145正式源/51张量保持；Lab150旧3889不变2说明有before，新4009非张量27本地张量/外27，12研究锁。.gitignore仅新增Lab150 pt排除。正式333+7；下一四正式页/两交互/本地验收再全部既定范围。无GPU/API/权重/安装/代理/费用/新阅读信用/browser/preview，旧听核审阅不扩；Goal active、持续私有push。\n').encode())
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode('utf8');dec=json.JSONDecoder();loc=s.index('"family": "混元 Hunyuan"');start=s.rfind('{',0,loc);old,used=dec.raw_decode(s[start:]);end=start+used;part=s[start:end]
entry=copy.deepcopy(next(x for x in old['entries'] if x['name']=='视觉理解与OCR'))
entry.update(state='primary_candidates_and_Lab150_complete_CPU_workflow_done_formal_pending',reading='reading/faithful-cells-recovery-v1.md',core_reading='reading/faithful-cells-core-v1.md',acceptance='faithful-cells-recovery-acceptance-v1.json',next='按faithful-cells-recovery-v1/adoption-next.md接四正式页/两交互/下载与阅读验收，再其他既定多模态。',Lab150_implemented='complete_CPU_workflow_with_short_diagnostics',Lab150_full_training_generation=True,Lab150_full_learning_executed=False,Lab150_GPU_executed=False,Lab150_CPU_diagnostics={'target_steps':6,'draft_steps':6,'training_payload_exact':True,'greedy_requests':24,'protocol_correct':0,'card_correct':0,'generation_pause_points':[0,1,7,13],'portable_commands':29},new_tiny_component_calls=246,new_autograd_calls=48,new_optimizer_updates=48,new_call_accounting_scope='current_batch_including_portable; tiny_component_calls=nested vision; autograd_calls=backward calls; longest run6',Lab150_accounting=account['combined'])
loc=part.index('"name": "视觉理解与OCR"');a=part.rfind('{',0,loc);_,used=dec.raw_decode(part[a:]);b=a+used;nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,n):
    lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*n+x for x in lines[1:])
part=part[:a]+fmt(entry,8)+part[b:]
for key,value in [('state','language_formal_scopes_done_vision_OCR_complete_CPU_workflow_done_formal_remaining'),('next','先集成混元视觉/OCR四正式页与交互，再其他多模态、全家族、Datawhale及整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/faithful-cells-recovery-v1.md'])]:
    k=part.rindex('"'+key+'":');a=part.index(':',k)+1
    while part[a].isspace():a+=1
    _,used=dec.raw_decode(part[a:]);part=part[:a]+fmt(value,4)+part[a+used:]
updated=s[:start]+part+s[end:];new=json.loads(updated);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='视觉理解与OCR']==[x for x in old['entries'] if x['name']!='视觉理解与OCR']
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in json.loads(s)['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];p.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'other_families_and_Hunyuan_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'log_append_only':(R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes()),'ignore_change_only_Lab150_pt_rule':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
put(D/'completion-state.json',{'goal':'active','parent_commit':parent,'formal_content':333,'navigation':7,'entire_book_complete':False,'Lab150_CPU_workflow_implemented':True,'full_learning_or_GPU_execution':False,'next':'adoption-next.md','live_processes':[],'private_commit_and_push':'pending_at_creation_verify_terminal_separately'})
print({'passed':True,'Lab_files':4009,'local_tensors':27,'locks':12,'full_CPU_workflow':True,'formal':333,'goal':'active'})
