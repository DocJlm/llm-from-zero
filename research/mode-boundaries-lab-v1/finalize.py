from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/146-mode-boundaries'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit'];assert read(D/'portability-check-v2.json')['passed'];draft=read(D/'draft-check.json');assert draft['passed'] and draft['strict_display_formulas']==10
for row in draft['files']:assert rec(R/row['path'])['sha256']==row['sha256']
checks={'data':'data-check-v2','protocol':'protocol-check-v1','model':'model-check-v2','cache':'cache-check-v1','routing':'routing-check-v1','reference':'reference-check-v1','scoring':'scoring-check-v2','recovery':'recovery-check-v2'}
for name,path in checks.items():assert read(L/path/'results.json')['passed']
score=read(L/'score-v2/results.json');assert score['total_requests']==12 and score['correct']==score['parseable']==0
statuses={p.name:read(p) for p in D.glob('*.status.json')};assert all(x['exit_code']==0 for x in statuses.values())
files=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in files:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
head='''
> **最新续作定位（Lab146便携实验v2完成）**：2026-10-24，Goal active，父b3701db6。1024世界/6144题/12288模式样本，267词元、732544参数无丢弃Top2；数据/训练/生成/评分采用v2。详reading/mode-boundaries-lab-v1.md与mode-boundaries-lab-acceptance-v1.json；最终包mode-boundaries-lab-v1/lab146-mode-boundaries-v2.zip。
>
> **关键修正与实测**：v1补查发现8组初值重复、5跨划分/20重复题面；原源/数据/运行/包保留，v2按初值四元组去重后重跑，跨组重复0。6与2+4训练payload精确，13词元中途恢复到143词元完整输出同字节；12请求正确0/解析0。24训练/19生成变异拒绝及真实读隔离通过。68成员336664B包外11命令（10成功+1覆盖拒绝）、13文件同字节、2步训练payload精确。
>
> **执行与下一**：含v1/v2/隔离/包外678根前向尝试677完成、34反向/6梯度调用/30分散更新，最长连续6步，0GPU/API/依赖/代理/费用。四候选与README各8节6题、完整设计8节/10严格式。下一Dense模型+A13B模型/带读+Lab146四正式页、交互/下载/本地验收；其余家族/多模态/Datawhale/整书公开保持。正式319+7、旧1698缓存/72Lab145/84正式源与五候选锁不变；无预览，旧B/旧审阅不扩，持续私有备份，未公开/complete。
>

'''
for name,addition in [('HANDOFF.md',head),('research/first-edition-remaining-20261021.md','\n> **2026-10-24 Lab146续作**：v2数据去重、原创模型/模式协议、短训练与生成恢复、评分/读隔离、便携包完成；旧v1初值重叠已保留并替代，详reading/mode-boundaries-lab-v1.md。下一Dense/A13B/带读/Lab146四正式页与本地验收。正式319+7，完整训练与多GPU仍完整设计；其他混元/家族/多模态/Datawhale/整书公开范围不缩，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b
p=R/'research/implementation-log.md';b=p.read_bytes();a='''

## 2026-10-24 Lab146模式、演算与答案边界便携实现

父b3701db6，Goal active。原创1024世界6144题/12288模式样本，独立文字解释器全核；267词元角色/字节隔离，4层8选2+共享/逐层KV/固定RoPE，实际732544参数，Dense控制288128/730496。模式配对、逐样本目标平均、答案区域CE、aux0.01接梯度、严格增量解析/缓存/训练/生成/评分全部落地。

首轮既定检查通过后补查发现v1基础初值重复8组、跨划分5组/规范题面20组；不是用worldID就能证明无重叠。原源/数据/结果/包保留，SCHEMA升v2、按abcd去重再划分，独立audit1024唯一/跨组0；受影响数据、模型、评分、6与2+4训练、生成恢复、读隔离与包外重跑。最终最长输入167；采用v2，原61文件不变、7根源原件另存。

最终9模型组、15cache拒绝、140路由算术/9逐行FFN/14源身份；92分块/12坏协议+2模式/4构造、独立评分夹具通过。训练6与2+4完整payload/指标相同，容器SHA不混作状态等价。生成12请求143词元（71/72），0正确0解析，11长度1EOS；13词元暂停时1完成/2inflight，恢复完整samples同字节。24训练与19生成变异payload拒绝，实际隔离读训练/生成子进程通过。旧B听核与旧独立审阅范围不扩。

最终68成员336664B包外11命令，8成功标准库-S、2Torch成功、1预期覆盖拒绝；13文件同字节，2步训练payload精确，临时目录留存不递归删除。含v1/v2/隔离/包外合678根前向尝试677完成、34backward/6autograd调用/30更新，最长连续6；直接FeedForward9及逐行FFN组件90另计。全量1000步/三seed、GRPO、多GPU仍完整设计，未用上游权重/生成API/新依赖/代理/GPU/费用。

99Lab非张量文件有SHA，四候选及README各8节6题、完整设计8节，7文件10严格式/本地链接三轮静态通过，原措辞稿和v1/v2结果保留。旧1698缓存/72Lab145/84最新正式源及五候选锁保持，正式319+7未动、无browser/preview、所有命令终态。直接Dense/A13B模型、A13B带读和Lab146四正式页/交互/下载本地验收；其余家族/多模态/Datawhale/全书公开目标不缩，持续私有commit/push，未公开/complete。
''';p.write_bytes(b+a.encode());assert p.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();mark=s.index('"family": "混元 Hunyuan"');start=s.rfind('{',0,mark);old,endrel=decoder.raw_decode(s[start:]);end=start+endrel;part=s[start:end];mark=part.index('"name": "A13B与小型Dense"');a=part.rfind('{',0,mark);entry,z=decoder.raw_decode(part[a:]);b=a+z;entry=copy.deepcopy(entry)
entry.update(state='Dense_A13B_source_and_Lab146_v2_CPU_portable_done_formal_integration_next',next='Dense模型/A13B模型/A13B带读/Lab146四正式页、原创交互、下载和本地验收。',reading='reading/mode-boundaries-lab-v1.md',acceptance='mode-boundaries-lab-acceptance-v1.json',candidates=['mode-boundaries-lab-v1/dense-candidate.md','mode-boundaries-lab-v1/a13b-candidate.md','mode-boundaries-lab-v1/paper-candidate.md','mode-boundaries-lab-v1/lab-candidate.md'],design='mode-boundaries-lab-v1/experiment-design.md',Lab146_implemented=True,Lab146_data_version='v2_unique_initial_quadruples',Lab146_longest_training_updates=6,Lab146_final_requests=12,Lab146_final_correct=0,Lab146_final_parseable=0,Lab146_package='mode-boundaries-lab-v1/lab146-mode-boundaries-v2.zip',lab='../labs/146-mode-boundaries/README.md',formal_integration=False,full_training_GPU_executed=False)
nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,6)+part[b:]
for key,value in [('state','Large_formal_done_Dense_A13B_Lab146_v2_done_family_incomplete'),('next','先完成Dense/A13B/带读/Lab146四正式页，再其余混元语言/多模态、其他家族/Datawhale与整书验收公开。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/mode-boundaries-lab-v1.md'])]:
 k=part.rindex('"'+key+'":');vstart=part.index(':',k)+1
 while part[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(part[vstart:]);part=part[:vstart]+fmt(value,4)+part[vstart+vend:]
updated=s[:start]+part+s[end:];new=json.loads(updated);previous=json.loads(s);nf=next(x for x in new['families'] if x['family']=='混元 Hunyuan');assert nf['entries'][0]==old['entries'][0] and nf['entries'][2:]==old['entries'][2:];assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in previous['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_and_remaining_firstLF_additions_reversible':True,'implementation_log_append_only':True,'other_families_and_Large_entry_preserved':True,'inbox_outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/n),'after':rec(R/n)} for n in files]})
pack=read(D/'package-manifest-v2.json');portable=read(D/'portability-check-v2.json');execution=read(D/'execution-summary.json');accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_Lab146_acceptance':True,'adopted_data':'labs/146-mode-boundaries/data-v2','v1_data_and_package_adopted':False,'supersession_evidence':rec(D/'data-overlap-adoption-v2.json'),'worlds':1024,'problems':6144,'mode_samples':12288,'max_supervised_input_tokens':167,'model_parameters':732544,'Dense_control_parameters':[288128,730496],'checks':{k:rec(L/v/'results.json') for k,v in checks.items()},'final_generation_requests':12,'final_generated_tokens':143,'correct':0,'parseable':0,'training_6_and_2_plus_4_payload_exact':True,'generation_inflight_restore_payload_and_output_exact':True,'training_payload_rejections':24,'generation_payload_rejections':19,'package_members':len(pack['members']),'package_bytes':pack['bytes'],'portable_commands':len(portable['commands']),'portable_expected_refusals':1,'same_byte_files':len(portable['same_byte_files']),'portable_training_payload_exact':True,'execution':execution,'formal_content':319,'navigation':7,'formal_integration':False,'Lab146_implemented':True,'DDP_expert_parallel_GRPO_implemented':False,'full_training_GPU_executed':False,'new_dependencies':0,'new_agents':0,'new_upstream_downloads':0,'new_reading_credit':0,'new_Datawhale_credit':0,'old_cache_files_unchanged':1698,'Lab145_files_unchanged':72,'latest_formal_source_files_unchanged':84,'browser_preview':False,'public_release':False,'whole_book_complete':False,'statuses_before_finalization':statuses,'next':'Four Dense/A13B/paper/Lab146 formal pages,widgets,downloads andlocal acceptance; entire remaining goal scope retained'}
ap=R/'research/mode-boundaries-lab-acceptance-v1.json';put(ap,accept)
lock=[D/n for n in ['dense-candidate.md','a13b-candidate.md','paper-candidate.md','lab-candidate.md','experiment-design.md','draft-check.json','execution-summary.json','preservation-check.json','lab-file-index.json','package-manifest-v2.json','portability-check-v2.json','package-adoption.json','data-overlap-adoption-v2.json','lab146-mode-boundaries-v2.zip']]+[ap,R/'research/manifests/mode-boundaries-lab-v1.json',R/'research/reading/mode-boundaries-lab-v1.md'];put(D/'final-draft-source-lock.json',[rec(p) for p in lock]);print({'passed':True,'goal':'active','formal_content':319,'lab_files':99,'package_members':68,'source_lock_files':len(lock)})
