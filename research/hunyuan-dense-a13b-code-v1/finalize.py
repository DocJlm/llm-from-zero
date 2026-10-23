from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
execution=read(D/'execution-summary.json');assert execution['passed_bounded_contracts'];draft=read(D/'draft-check.json');assert draft['passed'] and draft['strict_display_formulas']==6
for row in draft['files']:assert rec(R/row['path'])['sha256']==row['sha256']
statuses={p.name:read(p) for p in D.glob('*.status.json')};bad={k:v['exit_code'] for k,v in statuses.items() if v['exit_code']};assert bad=={'native-v1.status.json':1,'native-v2.status.json':1,'tokenizers-v1.status.json':1,'tokenizers-v2.status.json':1}
names=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in names:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
head='''
> **最新续作定位（Dense/A13B采用源码与CPU合同完成）**：2026-10-24，Goal active，父26d4d65b。原生四文件、两套配置/词表、851行远程wrapper及328行finetune全读；Large基底映射A13B/0124全部差异。47源账/38新缓存，详reading/hunyuan-dense-a13b-code-v1.md及hunyuan-dense-a13b-code-acceptance-v1.json。
>
> **实际结果**：含失败97根前向/95完成、5反向/0更新，另直接MoE7/门控7/RoPE6；原生15组、旧路径6组、位置边界2组、最终分词6组/停止36序列。原生alpha→factor边界、旧容量前缀依赖、缺logger/旧cache API、真实词表标记误监督已核。浮点过严断言、tiktoken环境缺失及错误预期旧构造失败均保留，解释/修正单列。
>
> **直接下一**：Lab146原创便携数据/模型/训练与生成恢复/独立评分/CPU至8GPU设计实现，然后Dense/A13B正式页/交互/下载。三候选各8节6题、设计8节/6严格式已更新；尚非Lab146实现。旧1660缓存/72Lab145/84正式源与四候选锁不变，正式319+7。0权重/优化更新/GPU/API生成/依赖/代理/费用，无预览；旧B与旧审阅不扩。其余家族/多模态/Datawhale/整书公开范围保持，持续私有备份，未公开/complete。
>

'''
for name,addition in [('HANDOFF.md',head),('research/first-edition-remaining-20261021.md','\n> **2026-10-24代码合同续作**：Dense/A13B采用语言源码、词表及CPU合同完成本批；见reading/hunyuan-dense-a13b-code-v1.md。直接Lab146实现及正式集成，其他混元/家族/多模态/Datawhale与整书公开范围保持；正式319+7，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;a=addition.encode();p.write_bytes(b[:i]+a+b[i:]);assert p.read_bytes().replace(a,b'',1)==b
log=R/'research/implementation-log.md';b=log.read_bytes();a='''

## 2026-10-24 Dense/A13B采用源码与必要CPU检查

父26d4d65b，Goal active。原生Dense配置189/运行514、MoE204/584，A13B配置319/tokenizer298/wrapper851、0124配置243/tokenizer296、现代finetune328全文；Large基底映射A13B模型10块21新行/训练14块22、0124模型44块814/训练3块1，全部差异实读。47源账、27下载均200/38缓存；分词数据不计教程，4modular/init未读、3框架片段范围明示，0新Datawhale/论文信用。

含失败97根前向95完成5反向0更新，另直接MoE7/门控7/RoPE6。普通原生缓存/恢复/头维/CE通过；alpha至factor边界短例差约.00582/.00496。旧A13B容量N3/N8前缀路径变化、整段/增量差.00485，缺logger与旧Cache拒绝保留；v4.41.2缓存片段只作显式兼容诊断，0124融合Dense差8.94e-8。原生Top1有限差分与QK非均匀norm顺序已核，不能把舍入残差当均衡目标。

8JSON两SHA组/6字典同SHA；Fast120818/128166与旧HY128167区分，7BPretrain缺tokenizer模块实报。两个真实词表+SFTDataset复现用户引用标记误监督和截断零目标，14EOS配置36固定序列通过。v1缺tiktoken→既有asr；v2错误预期旧构造失败→v3原构造成功，实际累计10尝试9构造（原v2漏计1，汇总纠正原件不改）。原生两次数值断言失败/导入耗时堆栈保留；最终13+2组与旧6组/边界2组分别接收。

三新候选各8节6题及Lab146设计8节，6严格式3链接两次静态通过，复读限定未生成/未加载原权重。旧1660缓存/72Lab145/84正式源及四候选锁保持，正式319+7未改。下一Lab146实际实现/便携包/正式三专题实验；其余家族多模态/Datawhale/整书公开不缩。0优化更新/GPU/权重/生成API/新依赖/代理/费用，无preview/browser；旧B/旧审阅沿用，受阻目录未触及，所有运行终态。持续私有commit/push，未公开/complete。
''';log.write_bytes(b+a.encode());assert log.read_bytes().startswith(b)
inbox=R/'research/model-source-inbox.json';s=inbox.read_bytes().decode();decoder=json.JSONDecoder();marker=s.index('"family": "混元 Hunyuan"');start=s.rfind('{',0,marker);oldfamily,endrel=decoder.raw_decode(s[start:]);end=start+endrel;ftext=s[start:end];entrymark=ftext.index('"name": "A13B与小型Dense"');a=ftext.rfind('{',0,entrymark);entry,z=decoder.raw_decode(ftext[a:]);b=a+z;entry=copy.deepcopy(entry)
entry.update(state='adopted_language_source_and_CPU_contracts_done_Lab146_implementation_next',next='实现Lab146原创数据/模型/恢复/评分/便携包，再正式专题/带读/实验集成。',reading='reading/hunyuan-dense-a13b-code-v1.md',acceptance='hunyuan-dense-a13b-code-acceptance-v1.json',candidates=['hunyuan-dense-a13b-code-v1/dense-candidate.md','hunyuan-dense-a13b-code-v1/a13b-candidate.md','hunyuan-dense-a13b-code-v1/paper-candidate.md'],design='hunyuan-dense-a13b-code-v1/experiment-design.md',full_adopted_code_read=True,code_scope='Native generated language/config files full; legacy full-read base+all differences; two tokenizers/full wrapper/selected training scripts; framework slices only, not whole repositories',formal_integration=False,Lab146_implemented=False,model_forward_calls=97,model_forward_completed=95,optimizer_updates=0,full_environment_reproduction=False)
for source in entry['sources']:
 if source['name'] in ['Hunyuan-A13B','Hunyuan-7B','Tencent-Hunyuan-7B-0124']:source['reading']+=';adopted_language_code_full_or_explicit_read_base_mapping_and_CPU_contracts'
nl='\r\n' if '\r\n' in ftext else '\n'
def fmt(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
ftext=ftext[:a]+fmt(entry,6)+ftext[b:]
for key,value in [('state','Large_formal_done_Dense_A13B_code_contracts_done_family_incomplete'),('next','Lab146原创实现和Dense/A13B正式集成，然后其余混元语言/多模态、其他家族/Datawhale和整书验收公开。'),('last_checked','2026-10-24'),('reading_records',oldfamily['reading_records']+['reading/hunyuan-dense-a13b-code-v1.md','reading/hunyuan-dense-a13b-code-files-v1.jsonl'])]:
 k=ftext.rindex('"'+key+'":');vs=ftext.index(':',k)+1
 while ftext[vs].isspace():vs+=1
 _,ve=decoder.raw_decode(ftext[vs:]);ftext=ftext[:vs]+fmt(value,4)+ftext[vs+ve:]
updated=s[:start]+ftext+s[end:];newobj=json.loads(updated);oldobj=json.loads(s);nf=next(x for x in newobj['families'] if x['family']=='混元 Hunyuan');assert nf['entries'][0]==oldfamily['entries'][0] and nf['entries'][2:]==oldfamily['entries'][2:];assert [x for x in newobj['families'] if x['family']!='混元 Hunyuan']==[x for x in oldobj['families'] if x['family']!='混元 Hunyuan'];assert updated[:start]==s[:start] and updated[start+len(ftext):]==s[end:];inbox.write_bytes(updated.encode())
put(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_and_remaining_firstLF_insertion_reversible':True,'log_append_only':True,'Large_and_other_family_entries_unchanged':True,'inbox_outside_Hunyuan_raw_bytes_unchanged':True,'files':[{'before':rec(D/'before'/name),'after':rec(R/name)} for name in names]})
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_source_and_CPU_acceptance':True,'source_ledger':rec(R/'research/reading/hunyuan-dense-a13b-code-files-v1.jsonl'),'source_mapping':rec(D/'source-review-map.json'),'execution':execution,'evidence':{name:rec(D/(name+'.json')) for name in ['native-check-v1','native-check-v2','native-tail-v1','legacy-check-v1','rope-boundary-v1','tokenizer-check-v1','tokenizer-check-v2','tokenizer-check-v3','stopping-check','draft-check','preservation-check']},'statuses_before_finalization':statuses,'formal_content':319,'navigation':7,'full_adopted_language_source_scope':True,'full_environment_reproduction':False,'Lab146_implemented':False,'formal_integration':False,'full_training_GPU_executed':False,'new_agents':0,'new_dependencies':0,'new_Datawhale_credit':0,'new_report_full_read_credit':0,'cache_files':38,'old_cache_files_unchanged':1660,'Lab145_files_unchanged':72,'latest_formal_source_files_unchanged':84,'browser_preview':False,'public_release':False,'family_complete':False,'whole_book_complete':False,'next':'Lab146 original portable implementation,formal pages; all remaining goal scope unchanged'}
ap=R/'research/hunyuan-dense-a13b-code-acceptance-v1.json';put(ap,accept)
lock=[D/n for n in ['dense-candidate.md','a13b-candidate.md','paper-candidate.md','experiment-design.md','draft-check.json','execution-summary.json','source-review-map.json','preservation-check.json','check-native.py','check-native-tail.py','check-legacy.py','check-rope-boundary.py','check-tokenizers.py','check-stopping.py']]+[ap,R/'research/manifests/hunyuan-dense-a13b-code-v1.json',R/'research/reading/hunyuan-dense-a13b-code-v1.md',R/'research/reading/hunyuan-dense-a13b-code-files-v1.jsonl'];put(D/'final-draft-source-lock.json',[rec(p) for p in lock]);print({'passed':True,'goal':'active','formal_content':319,'source_lock_files':len(lock),'next':'Lab146 implementation'})
