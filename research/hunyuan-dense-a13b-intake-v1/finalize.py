from pathlib import Path
import json,hashlib,subprocess,copy,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
checks={n:read(D/(n+'.json')) for n in ['template-check','table-check','geometry-check','readme-snippet-check','draft-check','preservation-check']};assert all(x['passed'] for x in checks.values())
statuses={p.name:read(p) for p in D.glob('*.status.json')};assert {k:v['exit_code'] for k,v in statuses.items() if v['exit_code']}=={'templates-v1.status.json':1}
assert checks['template-check']['attempts']==216 and checks['template-check']['rendered']==192 and len(checks['template-check']['original_parser_fixtures'])==8
assert len(checks['geometry-check']['cases'])==168
old_audio=R/'labs/114-multimodal-evidence/material-b-v1/material-review-v2.json';review=read(old_audio)
for row in review['files']+[review['scripts']]:assert sha(R/row['path'])==row['sha256']
old_review=R/'research/application-independent-review-acceptance-v1.json';assert read(old_review)['unresolved_review_findings']==0
write(D/'prior-user-replies-reconciliation.json',{'audio_review':rec(old_audio),'same_question_item_id':review['question_item_id'],'same_user_reply':review['user_reply_verbatim'],'original_WAV_and_script_SHA_unchanged':True,'new_listening_credit':False,'independent_review':rec(old_review),'unresolved_review_findings':0,'new_agents':0,'scope':'Reuse already satisfied replies; no repeat dispatch and no broader delegation.'})
files=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in files:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
head='''
> **最新续作定位（Dense/A13B原文与协议首批完成）**：2026-10-24，Goal active，父b225e54d。A13B14页文本/6原页，arXiv14页去重/10差异块/2原页；四README全读、三个小Dense变体映射。12当前+2历史检查点、4模板已核。详reading/hunyuan-dense-a13b-intake-v1.md与hunyuan-dense-a13b-intake-acceptance-v1.json。
>
> **本批检查**：168形状算术、216模板组合（192成功/24原模板拒绝）、8原创解析夹具、14基础行/20模式行/4平均；三候选各8节6题及Lab146完整CPU至8GPU设计/4严格式。0124身份漂移、显式头维、strip删sea、11/14与原12/14冲突已记录。作者模板脚本语法失败原件保留，修正v2通过；无模型运行。
>
> **直接下一**：完整采用Dense/MoE/旧发布源码与小张量/分词合同→Lab146实现→Dense/A13B正式页、交互和下载；其余混元/多模态/家族/Datawhale/整书公开范围保持。240新缓存有SHA，旧1420缓存/72Lab145/84正式源及三批候选锁不变；正式319+7。本批0模型/训练/GPU/生成API/依赖/代理/费用，无预览；旧B听核和1503–1514审阅已闭环，不重问/扩派。持续私有备份，未公开/complete。
>

'''
for name,addition in [('HANDOFF.md',head),('research/first-edition-remaining-20261021.md','\n> **2026-10-24续作**：Dense/A13B原文、模板与三候选/Lab146完整设计完成研究批，见reading/hunyuan-dense-a13b-intake-v1.md。正式仍319+7；完整采用源码/小配置合同、Lab146实现及正式集成待续。其他混元语言/多模态、其他家族、Datawhale与整书公开验收范围不缩，Goal active。\n\n')]:
 p=R/name;b=p.read_bytes();i=b.index(b'\n')+1;added=addition.encode();p.write_bytes(b[:i]+added+b[i:]);assert p.read_bytes().replace(added,b'',1)==b
log=R/'research/implementation-log.md';before=log.read_bytes();addition='''

## 2026-10-24 Dense/A13B原文与模式协议首批

父b225e54d，Goal active。固定早期0124/七月Dense/A13B及12当前+2首发历史检查点；144唯一下载/240缓存。A13B14文本页含引用、6原页7表1图；arXiv14页对齐10差异块全读/2原页不重计全文。四README全文、三小Dense同字节变体映射；源码仅两本地片段和旧tokenizer1–155。17旧Datawhale行SHA保持，A13B8条复用不新计。

168形状算术、216模板尝试192渲染24旧模板拒绝、8固定字符串、14基础/20共同模式/4平均通过；templates-v1作者语法失败0渲染，原件保留，v2终态0。源码README缺逗号/误用text与模板参数忽略、strip删sea、空system沙箱等边界已分开。三候选各8节6题及8节Lab146设计，4严格式/3链接通过；6144配对=12288模式样本，CLI与规划732544参数均未实现/实测。

旧1420缓存/72Lab145/84最新正式源及三候选锁保持，正式319+7未动。原B听核SHA及1503–1514审阅0未关闭项再次核对，不重派/扩权。0模型/优化/GPU/生成API/新依赖/代理/费用，无新preview/browser；当前采用源码与模型合同→Lab146→正式集成下一，其余家族/多模态/Datawhale/整书公开继续。源清单/真实范围/失败与维护字节均保留；持续私有commit/push，未公开/complete。
''';log.write_bytes(before+addition.encode());assert log.read_bytes().startswith(before)
# Replace only the A13B/Dense entry and the family's own status fields, preserving other raw objects.
inbox=R/'research/model-source-inbox.json';raw=inbox.read_bytes();s=raw.decode();decoder=json.JSONDecoder();marker=s.index('"family": "混元 Hunyuan"');start=s.rfind('{',0,marker);oldfamily,endrel=decoder.raw_decode(s[start:]);end=start+endrel;ftext=s[start:end]
entrymark=ftext.index('"name": "A13B与小型Dense"');a=ftext.rfind('{',0,entrymark);entry,z=decoder.raw_decode(ftext[a:]);b=a+z;entry=copy.deepcopy(entry)
sources=read(R/'research/manifests/hunyuan-dense-a13b-intake-v1.json')['repositories']
for source in entry['sources']:
 source['pinned_commit']=sources[source['name']]
 source['reading']= 'full_GitHub_report_and_English_README;code_partial' if source['name']=='Hunyuan-A13B' else ('full_Chinese_README;code_partial' if source['name']=='Hunyuan-7B' else 'README_dedup_mapping_and_substantive_differences_read')
entry['sources'].append({'name':'Tencent-Hunyuan-7B-0124','url':'https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-7B-0124','pinned_commit':sources['Tencent-Hunyuan-7B-0124'],'reading':'CN104_EN108_full;twoJan24_HF_config_snapshots;tokenizer_partial'})
entry.update(state='primary_reading_templates_candidates_and_Lab146_design_done_adopted_code_next',next='完整采用Dense/MoE/旧发布源码和小张量/词表检查，再Lab146实现与正式集成。',reading='reading/hunyuan-dense-a13b-intake-v1.md',acceptance='hunyuan-dense-a13b-intake-acceptance-v1.json',candidates=['hunyuan-dense-a13b-intake-v1/dense-candidate.md','hunyuan-dense-a13b-intake-v1/a13b-candidate.md','hunyuan-dense-a13b-intake-v1/paper-candidate.md'],design='hunyuan-dense-a13b-intake-v1/experiment-design.md',full_A13B_report_read=True,full_adopted_code_read=False,formal_integration=False,Lab146_implemented=False,model_forward_calls=0)
nl='\r\n' if '\r\n' in ftext else '\n'
def formatted(v,indent):
 lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
ftext=ftext[:a]+formatted(entry,6)+ftext[b:]
for key,value in [('state','Large_formal_done_Dense_A13B_primary_reading_design_done_family_incomplete'),('next','继续Dense/MoE/旧发布采用源码与Lab146实现及正式集成，然后其余混元语言/多模态、其他家族/Datawhale和整书验收公开。'),('last_checked','2026-10-24'),('reading_records',oldfamily['reading_records']+['reading/hunyuan-dense-a13b-intake-v1.md','reading/hunyuan-dense-a13b-files-v1.jsonl','reading/hunyuan-a13b-pages-v1.jsonl'])]:
 k=ftext.rindex('"'+key+'":');vstart=ftext.index(':',k)+1
 while ftext[vstart].isspace():vstart+=1
 _,vend=decoder.raw_decode(ftext[vstart:]);ftext=ftext[:vstart]+formatted(value,4)+ftext[vstart+vend:]
updated=s[:start]+ftext+s[end:];newobj=json.loads(updated);oldobj=json.loads(s);nf=next(x for x in newobj['families'] if x['family']=='混元 Hunyuan')
assert nf['entries'][0]==oldfamily['entries'][0] and nf['entries'][2:]==oldfamily['entries'][2:]
assert [x for x in newobj['families'] if x['family']!='混元 Hunyuan']==[x for x in oldobj['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(ftext):]==s[end:];inbox.write_bytes(updated.encode())
write(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_first_LF_insertion_old_bytes_recoverable':True,'remaining_first_LF_insertion_old_bytes_recoverable':True,'log_append_only':True,'inbox_other_families_raw_bytes_preserved':True,'Large_and_other_Hunyuan_entries_unchanged':True,'files':[{'before':rec(D/'before'/name),'after':rec(R/name)} for name in files]})
manifest=read(R/'research/manifests/hunyuan-dense-a13b-intake-v1.json')
accept={'date':'2026-10-24','parent_commit':parent,'goal':'active','passed_bounded_reading_protocol_acceptance':True,'scope':'Early/modern Dense and A13B primary reading,template checks,candidates and complete Lab146 design; no formal integration','unique_downloads':manifest['unique_downloaded_sources'],'cache_files':manifest['cache_files'],'reading':read(D/'reading-final.json'),'checks':{n:rec(D/(n+'.json')) for n in checks},'template_attempts':216,'template_rendered':192,'expected_original_template_refusals':24,'original_parser_fixtures':8,'geometry_cases':168,'formal_content':319,'navigation':7,'candidates':3,'candidate_sections_each':8,'answers_each':6,'design_sections':8,'strict_math':4,'local_links':3,'Lab146_implemented':False,'new_model_forward_training_GPU_tokenizer_calls':0,'new_Datawhale_credit':0,'new_agents':0,'new_dependencies':0,'generation_API_calls':0,'fees':0,'new_browser_preview_build':False,'source_read_limit':'Two installed source slices and historical tokenizer1–155 only; full adopted code pending','failed_script_retained':'templates-v1.status.json exit1 before rendering; source before/check-templates-v1.py.txt; finalv2 exit0','statuses_before_finalization':statuses,'old_cache_files_unchanged':1420,'Lab145_files_unchanged':72,'latest_formal_source_files_unchanged':84,'public_release':False,'family_complete':False,'whole_book_complete':False,'next':'Full adopted Dense/MoE/legacy code and necessary tokenizer/tensor checks,Lab146 implementation,formal pages; all remaining goal scope retained'}
acceptpath=R/'research/hunyuan-dense-a13b-intake-acceptance-v1.json';write(acceptpath,accept)
lock=[D/n for n in ['dense-candidate.md','a13b-candidate.md','paper-candidate.md','experiment-design.md','draft-check.json','template-check.json','geometry-check.json','table-check.json','reading-final.json','preservation-check.json','prior-user-replies-reconciliation.json']]+[acceptpath,R/'research/manifests/hunyuan-dense-a13b-intake-v1.json',R/'research/reading/hunyuan-dense-a13b-intake-v1.md',R/'research/reading/hunyuan-dense-a13b-files-v1.jsonl',R/'research/reading/hunyuan-a13b-pages-v1.jsonl'];write(D/'final-draft-source-lock.json',[rec(p) for p in lock])
print({'passed':True,'goal':'active','formal_content':319,'unique_downloads':manifest['unique_downloaded_sources'],'cache_files':manifest['cache_files'],'source_lock_files':len(lock)})
