from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/139-workflow-selection'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='c214796705af2f3bb4470d92b2fa235f3227f5ea'
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs','tests','research/minimax-m2-followups-v1'],cwd=R).strip()
data=read(L/'data-check-v1/results.json');control=read(L/'control-v1/results.json');model=read(L/'model-check-v2/results.json');portable=read(D/'portable-check.json');package=read(D/'package.json')
assert data['passed'] and data['projected_context_cases']==12288 and data['negative_cases']==26 and data['JSON_state_restore_boundaries']==111 and data['corrupted_state_rejections']==90
assert control['passed'] and control['selected']=='full-1'
assert model['passed'] and model['actual_counts']=={'forwards':27,'backwards':24,'optimizer_steps':5} and model['parameters']==524928
for f in ['control-v1','model-v1','model-v2','portable-v1']:assert read(D/(f+'.status.json'))['exit_code']==0
assert portable['passed'] and len(portable['commands'])==7 and all(x['exit_code']==0 for x in portable['commands']) and portable['outside_temp_removed'] and not Path(portable['external_path']).exists()
assert portable['control_rows_equal_excluding_walltime']==6144 and portable['model_actual_counts']==model['actual_counts']
assert package['members']==56 and package['manifest_entries']==55 and package['bytes']==556430 and sha(R/package['path'])==package['sha256']==portable['archive_sha256']
for row in read(L/'MANIFEST.json')['files']:assert sha(L/row['path'])==row['sha256']
for name in ['README.md','training-design.md']:assert len(re.findall(r'^## ',(L/name).read_text(encoding='utf8'),re.M))==8
assert (L/'README.md').read_text(encoding='utf8').count('<details>')==6
assert read(D/'request-negative-check.json')['passed']
cache=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1','minimax-m2-followups-v1']:
    rows=read(R/'research'/batch/'cache-file-index.json')
    for row in rows:assert sha(R/row['path'])==row['sha256']
    cache.append({'batch':batch,'unchanged':len(rows)})
assert sum(x['unchanged'] for x in cache)==739
files=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(L.rglob('*')) if p.is_file()]
writes={D/'lab-file-index.json':pack(files)}
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','previous_goal_turn':'progress','scope':'Portable Lab139 original dataset,scripted workflowselection,exactprobability,CPUloss/gradient/twoupdateresume diagnostic andfullCPUto8GPU design',
 'formal_content_unchanged':303,'navigation_unchanged':7,'worlds':256,'requests':2048,'train_requests_exported':1024,'world_split':[128,64,64],'six_workflows':True,'program_actor_NOT_model':True,
 'data_checks':{k:data[k] for k in ['projected_context_cases','max_prompt_units','negative_cases','JSON_state_restore_boundaries','corrupted_state_rejections']},
 'control':{'runs_including_portable':2,'requests_per_run':6144,'local_readonly_lookup_stages_per_control_run':24576,'auxiliary_reference_executions_not_in_that_count':True,'development_selected':'full-1','test_fixed_success_worlds':29,'test_selected_success_worlds':64,'test_worlds':64,'selection_saved_before_test_score_access':True,'invalid_test_selection_separate':True},
 'probability_runs_including_portable':2,'finite_development_assignments':64,'finite_development_plus_test_assignments':1024,
 'model':{'parameters':524928,'successful_diagnostics':3,'reference':'labs/139-workflow-selection/model-check-v2/results.json','each_counts':model['actual_counts'],'total_counts':{'forwards':81,'backwards':72,'optimizer_steps':15},'longest_continuous_updates':2,'full_SFT_runs':0,'autoregressive_answers':0,'seed':139,'worlds_per_check':1,'request_negative_rejections':3,'checkpoint_negative_rejections_per_run':4,'v1_then_input_identity_hardening_v2':True},
 'portable':{**package,'reader_commands':7,'all_exit0':True,'exact_reproduction_scope':'Data/requests/math/budget/checkdata bytes;6144controlrows excludingwallclock;modelnumerics andrestoredparameterSHA','CLI_no_write_rejections':2,'outside_temp_removed':True},
 'README_sections':8,'README_answers':6,'training_design_sections':8,'complete100step3seed_training_and_GPU':'Design retained;optionalexecution notnewmandatorypublicreleasegate',
 'GPU_DDP_runs':0,'new_dependencies':0,'cloud_fees':0,'new_agents':0,'external_API_tool_calls':0,'new_external_reading_credit':0,'new_Datawhale_credit':0,'old_cache':cache,'public_release':False,'full_edition_acceptance':False,
 'next':['Formal M2.1/M2.5/M2.7 comparison andLab139 integration,interactiveprobability/denominators,download/navigation/browseracceptance','M3/M3.1 adoptedmultimodal andremainingfamilies/Datawhale/fullbookacceptance/publicrelease']}
writes[R/'research/selection-lab-acceptance-v1.json']=pack(accept)
writes[R/'research/manifests/selection-lab-v1.json']=pack({'date':'2026-10-23','parent_commit':parent,'new_external_sources':[],'previous_reading':'reading/minimax-m2-followups-v1.md','lab_files':'../selection-lab-v1/lab-file-index.json','package':package,'old_cache':cache,'source_modifications':'Probability frompriororiginalcheck-arithmetic;decoder fromLab138originalcausalcore;others original. v1 modelsource snapshots matchedrecordedSHA.'})
note='''

> **最新续作定位（Lab139工作流程选择）**：2026-10-23，Goal active，父c2147967。原创labs/139-workflow-selection完成数据/合同/程序控制/概率/有界CPU诊断与便携包。256世界2048请求，世界级128/64/64，1024训练导出；四格式复用非格式OOD。README8节6答案、完整训练设计8节，正式仍303+7。详research/reading/selection-lab-v1.md与selection-lab-acceptance-v1.json。
>
> **实际检查**：12288上下文/26负例、111JSON恢复/90破坏状态；开发选full-1封存后测试，程序基线29/64/所选64/64，非模型成绩。程序每次6144请求/24576本地lookup阶段。CPU524928参数每次27前向24反向5更新（含重放，最长2步）；v1/v2/包外总81/72/15，0完整SFT/自由生成/GPU。v2补导出及全请求SHA；v1源码SHA保留。概率64/1024穷举通过，0新依赖/费用/代理。
>
> **最终包**：research/selection-lab-v1/lab139-workflow-selection-v1.zip，556430B/56成员，SHA c20525d1cfa52fe511efde9866bb0e19a59c77f91acb19c8024e79f9d2006be7。包外中文空格7命令退出0；数据/请求/数学同字节，6144控制行除实时时间一致，模型数值/恢复SHA一致。2CLI拒绝无写，temp已清，所有命令终态。
>
> **直接下一步**：前批M2后续版本model-candidate与Lab139接正式对照/实验页、概率与分母交互、导航下载/构建/浏览器验收；再M3/M3.1、采用多模态、其他家族/Datawhale与整书验收公开。100步三seed/生成/多GPU保留完整设计，不新增为发布必须实跑门槛。用户B音频确认沿用。
>
> **保护**：739旧缓存SHA保持，docs/tests/旧labs未改；本批无新外部阅读信用、无网站构建/浏览器/预览。首LF/12558B尾/日志前缀/非MiniMax对象保护，持续私有commit/push，不提前公开/Pages/complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 Lab139程序选择、数据与有界CPU检查

父c2147967；新增Lab139，256世界/2048请求/1024训练导出，12288提示组合、26负例、111JSON恢复、90破坏状态。程序六候选开发选full-1先封存再测试，基线29/64/所选64/64只代表注入故障的程序教师。精确概率64/1024参考通过，四模板复用与双问题具体化在模型运行前声明。

524928参数CPU诊断每次27/24/5，v1加入口SHA校验后v2、包外共81前向72反向15含重放更新，最长连续2步；0完整SFT/自由生成/GPU/新依赖/费用/代理。完整100步三seed及多GPU保持设计，不增设用户未要求的必须实跑条件。

556430B/56成员ZIP包外中文空格7命令退出0，6144控制行去时间相同、数据请求数学字节相同、模型数值与恢复SHA相同。2CLI拒绝无写，temp清，所有句柄终态。README8节6答案/设计8节，正式仍303+7。下一M2后续与Lab139正式交互/导航下载/浏览器验收，再其他家族/多模态/Datawhale/完整首版公开。739缓存与维护字节保护，B音频确认沿用，Goal active私有备份。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：Lab139原创256世界/程序选择/有界CPU诊断及56成员便携包完成，包外7命令通过；正式仍303+7。下一M2.1/2.5/2.7与Lab139正式内容/交互/下载/浏览器验收，再M3/M3.1/多模态/其他家族/Datawhale与完整首版公开。100步三seed/多GPU为完整设计，不新增强制实跑门槛。详reading/selection-lab-v1.md。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n
for name in ['MiniMax-M2.1','MiniMax-M2.5','MiniMax-M2.7']:
    e=next(x for x in o['entries'] if x['name']==name);e['followup_research'].update(portable_lab='labs/139-workflow-selection',portable_lab_reading='reading/selection-lab-v1.md',portable_lab_acceptance='selection-lab-acceptance-v1.json',portable_zip='research/selection-lab-v1/lab139-workflow-selection-v1.zip')
o['next']='以M2后续版本候选与Lab139做正式对照/实验页、交互、下载和浏览器验收；继续M3/M3.1、采用多模态及其他家族/Datawhale/整书验收公开。完整大训练保留设计，不新增必须实跑条件。';o['reading_records'].append('reading/selection-lab-v1.md');o['last_checked']='2026-10-23'
ls=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=ls[0]+''.join(nl+'    '+x for x in ls[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_cache_unchanged':739})
for p,data in writes.items():
    assert not p.exists() or p.relative_to(R).as_posix() in maintenance
    p.write_bytes(data)
print(json.dumps({'passed':True,'lab_files':len(files),'package_members':56,'old_cache':739,'formal_content':303,'goal':'active'}))
