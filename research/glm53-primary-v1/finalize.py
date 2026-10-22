from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):assert not p.exists(),p;p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
reading=read(D/'reading-summary.json');cpu=read(D/'cpu-scope-checks-v1.json');manifest=read(R/'research/manifests/glm53-primary-v1.json')
assert reading['records']==41 and reading['source_http_errors']==[] and len(manifest['sources'])==41
for row in read(D/'cache-inventory.json'):assert sha(R/row['path'])==row['sha256']
for row in [json.loads(l) for l in (R/'research/reading/glm53-primary-files-v1.jsonl').read_text(encoding='utf-8').splitlines()]:assert sha(R/row['path'])==row['sha256']
assert len(read(D/'visual-reading.json')['images'])==11
assert cpu['template_renders']==len(cpu['template_cases'])==78 and cpu['indexer_forward_calls']==127
assert len(cpu['indexer_cases'])==36 and cpu['causal_prefix_comparisons']==78 and not cpu['cache_path_executed']
assert cpu['indexer_source_sha256']==sha(R/'.references/glm53-primary-v1/transformers/modeling_glm5_next.py')
assert "Browser 'glm53research' closed" in (D/'browser-close.log').read_text(encoding='utf-8')
candidate=(D/'model-candidate.md').read_text(encoding='utf-8')
assert len(re.findall(r'^## \d+\.',candidate,re.M))==8
assert candidate.count('<details>')==candidate.count('</details>')==candidate.count('<summary>')==candidate.count('</summary>')==6
assert all(len(x.strip())>30 for x in re.findall(r'</summary>(.*?)</details>',candidate,re.S))
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs'],cwd=R).strip()
assert subprocess.check_output(['git','check-ignore','.references/glm53-primary-v1/hf/GLM-5.3/config.json'],cwd=R).strip()
acceptance={'parent_commit':'d19f0ec9905baa3f859c9ec57a51e1f7f897c188','scope':'GLM5.3/Flash bounded primary reading, model candidate and experiment design; not formal website or model deployment',
 'reading':reading,'model_revisions':manifest['model_revisions'],'transformers_revision':manifest['transformers_revision'],
 'candidate_sections':8,'candidate_answers':6,'formal_content_count':288,'navigation_count':7,'formal_pages_changed':0,
 'template_renders':78,'isolated_upstream_indexer_forward_calls':127,'direct_pooling_calls_in_addition_to_forward':2,
 'left_padding_cases':36,'causal_prefix_comparisons':78,'full_model_forward_calls':0,'tokenizer_calls':0,'backward_calls':0,'optimizer_steps':0,'weights_downloaded':0,'GPU_calls':0,'fees':0,'new_dependencies':0,'new_agents':0,
 'upstream_code_execution':'two fixed Jinja templates and AST-extracted Glm5NextTextIndexer, cache=None; execution is not zero',
 'source_script_sha256':sha(D/'check-cpu-scopes.py'),'cpu_result_sha256':sha(D/'cpu-scope-checks-v1.json'),'completed_exec_handle':59332,'observed_exit_code':0,
 'design_only':{'sequences':512,'splits':[384,64,64],'queries_per_sequence':5,'learned_parameters':1152,'runs':3,'updates_per_run':1024,'global_batch':16,'total_query_presentations':49152,'data_and_trainer_implemented':False},
 'known_pending':['SAO and mHC original-paper reading','Flash full config migration/cache/processor call path','source image PDF and interactive media','original portable IndexPool lab and formal integration','all other approved families and full-book acceptance'],
 'browser_closed':True,'preview_started':False,'pending_commands':False,'public_release':False,'full_edition_acceptance':False,'goal_status':'active'}
save(R/'research/glm53-primary-acceptance-v1.json',acceptance)
history='''# 本批过程与检查边界

- 起点d19f0ec9，main与私有origin同步、工作树干净；上一goal轮为progress。
- 首次在整个research中检索命中大量before历史快照，停止该只读检索（82764 Ctrl-C终态1），改查当前文件/指定台账。不把截断输出标成已读；另一次读取大配置因量化排除列表截断，后续改为结构字段+列表程序计数，未授列表逐条阅读信用。
- PowerShell不替rg展开文件名通配符，初次路径参数报123，后改目录配-g。只对systems-batch35-self*.jsonl作GLM5.3查询，没有命中不等于全库不存在相关教程。
- 两博客真实浏览器抓取全文/图像，11图实际看，未看内嵌PDF/另一报告全部内容。网页原文/截图留.references；不提交。
- 固定模型卡与许可存在真实差异；书面保留模型名/评测基线/严重性口径冲突。配置和框架mask命名衔接只作待核静态疑点，未伪报全模型失败或成功。
- CPU单次脚本终态0；78模板渲染、127隔离Indexer forward、2额外直接池化调用，36左padding/78因果前缀比较通过。模板部分工具结果可接受，标记不代表媒体编码器。没有cache路径、分词器、模型训练/GPU或新依赖。
- 候选稿的details/summary标签在静态检查前修正，因果分组例子改为“五到八”；正式docs/labs未改，不重复跑上一批287测试或构建来冒充新网页验收。
- glm53research关闭，无预览、运行中CPU/浏览器。交接首LF插入、历史尾与实施日志前缀受保护。持续私有备份，Goal active。
'''
(D/'verification-history.md').write_bytes(history.encode())
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
text='''

> **最新续作定位（GLM5.3/Flash研究批）**：2026-10-22，Goal active，父d19f0ec9。两官方博客可见正文/表/脚注、11正文图实际读；四HF固定发布物与Transformers360d22e2采用范围形成41条台账。模型候选8节6答案，实验设计落盘；未接正式网页，仍288内容+7导航。见research/reading/glm53-primary-v1.md及glm53-primary-acceptance-v1.json。
>
> **关键结论与边界**：5.3沿用5.2底座，Flash为34线性/11稀疏新多模态底座；5.3独立许可与Flash MIT不同。池4先选组再展开原位置，预算2048可加3尾位；参考缓存不等同生产压缩布局。固定框架不含MTP，layer_types名称衔接仍待完整调用核；未宣称完整模型部署通过。
>
> **真实执行**：78模板渲染、127隔离上游Indexer前向、2额外直接池化调用；36左padding/78前缀比较通过。确有这两类上游代码执行，cache=None；0语言模型/分词/反向/训练/权重/GPU/费用/新依赖/代理。512序列/1152参数/3run/49152查询呈现全为设计，未实现数据与训练器。
>
> **直接下一步**：SAO原文2607.07508与mHC采用范围、Flash配置迁移/缓存/视觉管线，再原创可移植池化实验与正式集成。5.1视频/旧15图、新Flash PDF/报告媒体、其余全部家族/多模态/Datawhale正文Notebook练习媒体及整书覆盖/许可/性能/上线验收继续，B音频完整听核沿确认。
>
> **收尾**：glm53research已关，无本地预览、CPU/浏览器待poll。41HTTP对象200、58缓存ignored；上游快照不提交，首LF/尾12558B/日志前缀保留。持续私有commit/push，完整首版前不公开、不启Pages、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=text.replace('\n','\r\n').encode();p.write_bytes(old[:n]+add+old[n:])
assert p.read_bytes()[n+len(add):]==old[n:] and hashlib.sha256(p.read_bytes()[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
text='''

## 2026-10-22 GLM5.3/Flash固定发布物、源码范围与候选稿

父d19f0ec9。两官方博客可见正文和11图实际读，四HF固定发布物、Transformers360d22e2按范围登记41条，41HTTP200/58缓存ignored。新论文全文和Datawhale全文信用均0；不把全文/区段/diff/重复/元数据混计。

两支底座/独立许可与MIT/配置层数区别明确；池4选组后展开、最多2048+3尾位，参考缓存/生产优化、有限Sinkhorn/全网络稳定不同。图表基线/模型命名/严重性口径冲突保留；固定框架不含MTP、layer_types衔接仍待完整调用检查。

一CPU run真实78模板渲染、127隔离Indexer前向、2额外直接池化；36左padding/78前缀检查通过。上游模板/小类确实执行，cache=None；无语言模型/分词/反向/训练/权重/GPU/费用/新依赖/代理。候选稿8节6答案，512序列/1152参数/3run/49152查询呈现只是设计。正式288内容+7导航不变，不重跑旧网站测试冒充新验收。

浏览器关闭，无预览/待poll；首LF/12558B尾/日志前缀保护，B听核沿确认。下一SAO2607.07508、mHC/Flash配置缓存媒体路径、原创实验与正式集成，以及其余全部家族与阅读/总验收；私有持续备份，Goal active。
'''
p.write_bytes(old+text.replace('\n','\r\n').encode());assert p.read_bytes().startswith(old)
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-22续更：GLM5.3/Flash两博客/11图、四固定发布物与选定源码完成本批41条阅读核；8节候选与实验设计，正式仍288内容+7导航。下一SAO/mHC原文、Flash配置/缓存/视觉路径、原创池化实验与正式集成；全书其余范围保留，详reading/glm53-primary-v1.md。\r\n'.encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "GLM"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
obj['entries'].append({'name':'GLM-5.3 and GLM-5.3-Flash selected primary research','state':'blogs_cards_selected_code_and_candidate_done_SAO_mHC_media_full_pipeline_and_formal_integration_pending','source_manifest':'manifests/glm53-primary-v1.json','reading_record':'reading/glm53-primary-v1.md','acceptance':'glm53-primary-acceptance-v1.json','model_candidate':'research/glm53-primary-v1/model-candidate.md','execution':'78 fixed Jinja renders;127 AST-extracted Indexer CPU forwards;2 additional pooling calls;no cache/model/weights/backward/GPU','pending':'SAO2607.07508,mHC,full configuration/cache/vision path,original portable experiment,formal integration;unread linked media and other full family scope'})
obj['state']='selected_GLM53_Flash_primary_scopes_done_later_method_media_formal_and_full_family_incomplete'
obj['next']='SAO2607.07508与mHC原文采用范围，Flash配置迁移/缓存/视觉管线与原创池化实验，再正式集成；旧5.1视频/15图、新Flash PDF和报告媒体、其余全家族/多模态/Datawhale和总验收继续。'
obj['reading_records']+=['reading/glm53-primary-v1.md','reading/glm53-primary-files-v1.jsonl']
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=nl.join([lines[0]]+['    '+x for x in lines[1:]])
p.write_bytes((s[:start]+rep+s[end:]).encode());assert p.read_bytes().startswith(s[:start].encode()) and p.read_bytes().endswith(s[end:].encode())
save(D/'maintenance-preservation.json',{'handoff_historical_tail_sha256':hashlib.sha256((R/'HANDOFF.md').read_bytes()[-12558:]).hexdigest(),'handoff_first_LF_only_insertion':True,'implementation_old_prefix_preserved':True,'inbox_outside_GLM_preserved':True,'remaining_first_LF_only_insertion':True})
print(json.dumps({'bounded_research_acceptance':True,'candidate_sections':8,'answers':6,'formal_count_unchanged':288,'goal':'active'}))
