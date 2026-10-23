from pathlib import Path
import ast,hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/140-sparse-blocks';C=R/'.references/minimax-msa-interface-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='b00063e9a17856fac7c660ecce687adf60fbc72f'
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','tests','labs/139-workflow-selection'],cwd=R).strip()
data=read(L/'data-check-v2/results.json');ref=read(L/'reference-v2/results.json');model=read(L/'model-check-v2/results.json');control=read(L/'control-v1/summary.json');package=read(D/'package.json');external=read(D/'external-check.json')
assert data['passed'] and data['worlds']==512 and data['requests']==1024 and data['max_total_tokens']==203 and len(data['corruption_rejections'])==13
assert ref['passed'] and ref['CSR_scenarios']==27 and ref['attention_combine_comparisons']==1152 and len(ref['corruption_rejections'])==9
assert model['passed'] and model['parameters']==97280 and model['actual_counts']=={'model_forwards':20,'backward_calls':14,'optimizer_steps':6} and model['longest_continuous_updates']==3
assert control['cases']==27648 and len(control['groups'])==162
assert package['bytes']==645395 and package['members']==31 and package['sha256']==sha(R/package['path'])==external['package_sha256']
assert external['passed'] and len(external['commands'])==6 and all(x['exit_code']==0 for x in external['commands']) and len(external['compared_files'])==15 and external['all_reference_outputs_equal_bytes']
assert read(D/'upstream-metadata-check.json')['passed'] and read(D/'v1-regression-check.json')['passed']
assert (R/'.references/lab140-external-run').is_dir()
assert subprocess.check_output(['git','check-ignore','.references/lab140-external-run/中文 空格/140-sparse-blocks/README.md'],cwd=R).strip()
manifest=read(L/'MANIFEST.json')
with zipfile.ZipFile(R/package['path']) as z:
    for row in manifest['files']:
        assert sha(L/row['path'])==row['sha256'] and hashlib.sha256(z.read('140-sparse-blocks/'+row['path'])).hexdigest()==row['sha256']
total={k:0 for k in model['actual_counts']}
for path in [L/'model-check-v1/results.json',L/'model-check-v2/results.json']:
    for k,v in read(path)['actual_counts'].items():total[k]+=v
for k,v in external['new_model_counts'].items():total[k]+=v
assert total=={'model_forwards':60,'backward_calls':42,'optimizer_steps':18}
oldcache=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1','minimax-m2-followups-v1','minimax-m3-primary-v1']:
    rows=read(R/'research'/batch/'cache-file-index.json')
    for row in rows:assert sha(R/row['path'])==row['sha256']
    oldcache.append({'batch':batch,'unchanged_files':len(rows)})
assert sum(x['unchanged_files'] for x in oldcache)==944
for row in read(R/'research/minimax-followups-formal-v1/lab139-before.json'):assert sha(R/row['path'])==row['sha256']
drafts=[]
for p in [D/'model-candidate.md',D/'paper-candidate.md',L/'README.md',L/'training-design.md']:
    s=p.read_text(encoding='utf8');assert len(re.findall(r'^## ',s,re.M))==8
    assert s.count('<details>')==(0 if p.name=='training-design.md' else 6)
    for target in re.findall(r'\]\(([^)]+)\)',s):
        if not target.startswith(('http://','https://','#')):assert (p.parent/target.split('#')[0]).resolve().is_file(),target
    drafts.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'sections':8,'answers':s.count('<details>')})
for p in list(L.glob('*.py'))+list(D.glob('*.py')):ast.parse(p.read_text(encoding='utf8'))
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.iterdir()) if p.is_file()];assert len(cache)==2
files=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(L.rglob('*')) if p.is_file()];assert len(files)==35
source=read(D/'interface-acquisition.json')
for x in source:
    assert sha(R/x['path'])==x['sha256']
    if x['path'].endswith('/interface.py'):x.update(reading='partial',read_lines=[[1,301],[600,767],[1221,1330]],total_lines=2011,observation='ActualAPI requirescu_kwithpagedtable,layoutHkvbeforepage,pageequalsblock,BF16/FP8;CPUmetadataonly1positive4negative')
    else:x.update(reading='full_text_read',read_lines=[[1,411]],total_lines=411,observation='Block-major batchpackedCSR,localqueryIDs,stableordering;runtimewrapperdelegatestoSM100;strictlabrejectsduplicateandnon-1padding')
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','formal_content':305,'navigation':7,'scope':'Lab140 portableoriginaldata/reference/programcontrols/CPUgradientresume andcompleteexperimentdesign;formalwebpending',
 'upstream':{'files':2,'interface_lines_read':579,'interface_full_lines':2011,'index_utils_full_lines_read':411,'metadata_positive':1,'metadata_rejections':4,'GPU_execution':False},
 'dataset':{'worlds':512,'requests':1024,'split_worlds':[320,96,96],'vocabulary':128,'max_total_tokens':203,'target_tokens':4,'rejections':13},
 'reference':{'scenarios':27,'attention_comparisons_per_run':1152,'runs':3,'max_absolute_error':ref['max_absolute_error'],'KL_finite_differences_per_run':2,'final_negative_cases':9},
 'program_control':{'cases_per_run':27648,'actual_runs':2,'unique_parameter_groups':162,'not_a_model_score':True},
 'model':{'parameters':97280,'runs':3,'per_run_counts':model['actual_counts'],'actual_total_counts':total,'longest_continuous_updates':3,'complete_training_runs':0,'generated_answers':0,'gradient_error':model['microbatch_gradient_max_error'],'restore_boundaries':[1,2],'corruption_rejections':8,'checkpoint_files_distributed':False},
 'corrections':['v1 boolCSRrow accepted becauseFalse==0;v2strictintrejects','v1 malformedworldSHA accepted;v2checks64lowerhexformat;v1sourcesandregressionretained'],
 'drafts':drafts,'package':package,'external':{'six_commands_exit0':True,'identical_output_files':15,'overwrite_rejected_without_change':True,'temporary_dir_retained_after_policy_rejection':True,'policy_reason':'blocked by policy','cleanup_process_started':False},
 'old_cache':oldcache,'old_Lab139_files_unchanged':57,'lab_files':35,'new_agents':0,'new_dependencies':0,'cloud_fees':0,'GPU_DDP_runs':0,'new_paper_full_reading':0,'new_Datawhale_credit':0,'new_build_browser_preview':False,'all_started_commands_terminal':True,
 'next':['M3/MSA/Lab140 threeformalpages,interactions,downloadsandlocalbrowseracceptance','RemainingMiniMax/multimodal/otherfamilies/Datawhale/fullfirsteditionacceptanceandpublicrelease'], 'full_edition_acceptance':False,'public_release':False}
writes={D/'cache-file-index.json':pack(cache),D/'lab-file-index.json':pack(files),R/'research/sparse-block-lab-acceptance-v1.json':pack(accept),R/'research/manifests/sparse-block-lab-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'sources':source,'previous_primary_manifest':'minimax-m3-primary-v1.json','lab_file_index':'../sparse-block-lab-v1/lab-file-index.json','package':package,'source_snapshots_committed':False})}
writes[R/'research/reading/sparse-block-lab-files-v1.jsonl']=(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in source)).encode()
maint=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for n in maint:assert (R/n).read_bytes()==(D/'before'/n).read_bytes()
note='''

> **最新续作定位（Lab140因果选块与索引器梯度）**：2026-10-23，Goal active，父b00063e9。原创labs/140-sparse-blocks完成512世界/1024请求、world级320/96/96、严格CSR/LSE与程序控制、97280参数CPU梯度/三步恢复诊断。README8节6答案、完整训练设计8节。正式仍305内容+7导航。详research/reading/sparse-block-lab-v1.md与sparse-block-lab-acceptance-v1.json。
>
> **实际结果**：27几何/每次1152数值对照、13数据负例/9CSR负例；27648程序控制非模型分数。CPU每次20前向14反向6更新含重放，v1/v2/包外总60/42/18，最长3步，无完整训练/生成/GPU。修复boolCSR行及SHA格式两缺口，旧源码/结果和实际v1接受v2拒绝回归保留。
>
> **接口**：MSA interface2011行仅579行定点读、sparse_index_utils411行全读；实际分页同时需cu_k/page_table，布局Hkv在page前、页等于块、输入BF16/FP8；旧README不同。元数据CPU一正四负，不称完整CUDA运行。原M3/MSA两候选已更新并连接Lab140。
>
> **便携包**：research/sparse-block-lab-v1/lab140-sparse-blocks-v1.zip，645395B/31成员，SHA4ee0e5ce47eecf3deaeb3c0ef43fa25b5cd822e0ba76432a3aa9c6be48c7f221。中文空格包外六命令各0，15输出逐字节同参考，覆盖拒绝且无改。临时.references/lab140-external-run递归删除被自动审批blocked by policy拒绝，进程未启动，保持忽略目录原位，不换壳/移动绕过。
>
> **直接下一步**：M3/MSA/Lab140三正式页与原创交互/下载、本地网页验收；再其他MiniMax/多模态/家族/Datawhale和整书验收公开。200步3seed/多GPU保留完整设计不新增强制实跑。B音频确认沿用。
>
> **保护**：944旧缓存与57Lab139 SHA保持，docs/tests未改；所有已启动命令终态，无新浏览器/预览/依赖/费用/代理。首LF/12558B历史尾/日志前缀/非MiniMax对象保护，持续私有commit/push，未公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';log='''

## 2026-10-23 Lab140因果选块/严格CSR/索引器梯度

父b00063e9；512世界1024请求、320/96/96、203token最大，13数据负例；27CSR几何/1152数值对照与9破坏状态。27648程序控制保留全部组合，不当模型分数。97280参数CPU每次20前向14反向6更新含重放，三次总60/42/18、最长连续3步；KL/LM路由、全选/因果/padding/梯度累积及1/2步恢复一致，8损坏拒绝。bool行号与世界SHA格式漏洞修复并保留v1源码和v1接受/v2拒绝证据。

MSA两固定源、interface579/2011行与index_utils411全行读，分页cu_k与page_table实际同时必需，旧README轴序/页大小/输入dtype不同；CPU元数据一正四负，不执行CUDA。README8节6答案与8节CPU至8GPU设计，两候选更新。ZIP645395B/31成员SHA4ee0e5ce47eecf3deaeb3c0ef43fa25b5cd822e0ba76432a3aa9c6be48c7f221；中文空格六命令0、15结果同字节。临时递归删除自动审批blocked by policy，未启动，保留忽略目录无绕过。

正式305+7，944旧缓存/57Lab139保持，docs/tests未改，所有运行终态、无新浏览器/预览/依赖/费用/代理。下一M3/MSA/Lab140正式交互下载及网页验收，再其余家族/多模态/Datawhale/整书公开。完整训练仍设计，B音频确认沿用，Goal active私有备份。
''';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;t='\r\n> 2026-10-23续更：Lab140原创512世界/严格CSR/97280参数CPU梯度与三步恢复、31成员包已完成本批；包外六命令0、15输出同字节。MSA接口文档差异已定点澄清，正式305+7。下一M3/MSA/Lab140三正式页、交互/下载/浏览器验收，再全家族/多模态/Datawhale与整书验收公开。完整训练/GPU为设计。详reading/sparse-block-lab-v1.md。\r\n';writes[p]=old[:i]+t.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n
for name in ['MiniMax-M3','MiniMax-M3.1 Flash']:
    e=next(x for x in o['entries'] if x['name']==name);e['state']='primary_andLab140_boundedportablechecks_done_formalwebpending'
    e['Lab140']={'path':'labs/140-sparse-blocks','reading':'reading/sparse-block-lab-v1.md','acceptance':'sparse-block-lab-acceptance-v1.json','package':package['path'],'sha256':package['sha256'],'training_design':'labs/140-sparse-blocks/training-design.md','actual_model_counts':total,'full_training_GPU':'design_only','formal_integration':False}
    e['current_model_candidate']='research/sparse-block-lab-v1/model-candidate.md';e['current_paper_candidate']='research/sparse-block-lab-v1/paper-candidate.md'
o['state']='MiniMax01_M1_M2_followups_formal_local_done_M3_M31_Lab140_ready_formal_multimodal_remainingfamily_pending';o['next']='M3/MSA/Lab140三正式页及交互下载/本地浏览器验收，再其余MiniMax/多模态/家族/Datawhale和全书验收公开。'
o['reading_records'].extend(['reading/sparse-block-lab-v1.md','reading/sparse-block-lab-files-v1.jsonl']);o['last_checked']='2026-10-23'
ls=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_firstLF':True,'HANDOFF_tail_bytes':12558,'tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_cache_files':944,'old_Lab139_files':57})
for p,data in writes.items():
    assert not p.exists() or p.relative_to(R).as_posix() in maint;p.write_bytes(data)
print(json.dumps({'passed':True,'lab_files':len(files),'old_cache':944,'package_members':31,'model_counts':total,'goal':'active'}))
