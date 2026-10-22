from pathlib import Path
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-code-v1';S=R/'.references/minimax-m2-primary-v1/hf'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
parent=git('rev-parse','HEAD').decode().strip();assert parent=='2924701b9e2911758f9617a9242779f8a52a4b3d'
assert not (D/'content-check.json').exists()
raw=read(D/'model-check-v1/results.json');adapted=read(D/'model-compat-v2/results.json');template=read(D/'template-check-v2/results.json');guide=read(D/'guide-check.json');metadata=read(D/'metadata-check.json');sources=read(D/'source-reading.json');media=read(D/'media-reading.json')
assert not raw['passed'] and raw['counts']=={'root_model_forwards':1,'backward_calls':0,'optimizer_steps':0}
assert raw['error']['type']=='TypeError' and 'wrapped_fn()' in raw['error']['message'] and 'full=model(tokens,use_cache=False).logits' in raw['error']['traceback']
assert adapted['passed'] and adapted['counts']=={'root_model_forwards':8,'backward_calls':1,'optimizer_steps':0,'completed_root_model_forwards':8}
assert adapted['parameter_count']==14640 and adapted['grad_tensors']==adapted['parameter_tensors']==45
assert template['passed'] and template['case_count']==16 and template['rejections']==3
assert guide['passed'] and guide['case_count']==14 and guide['AST_pass']==6 and guide['AST_fail']==1 and metadata['passed']
assert media['count']==23 and len(sources['sources'])==9
for name,expected in [('model-check-v1',1),('model-compat-v2',0),('template-check-v1',1),('template-check-v2',0)]:assert read(D/(name+'.status.json'))['exit_code']==expected
for name,script in [('model-check-v1','check-model-raw-v1.py'),('model-compat-v2','check-model.py')]:
 p=read(D/name/'provenance.json');assert sha(D/name/'results.json')==p['results_sha256'] and sha(D/script)==p['script_sha256']
assert sha(D/'check-template.py')==template['source_script_sha256']
for x in template['cases']:
 if x['outcome']=='rendered':assert sha(R/x['path'])==x['sha256']
for x in sources['sources']+media['rows']:assert sha(R/x['path'])==x['sha256']
assert sha(C/'guide-parser.py')==guide['parser_sha256']
assert (C/'compat-4.57.3/modeling_minimax_m2.py').read_bytes()==(S/'modeling_minimax_m2.py').read_bytes().replace(b'@check_model_inputs\n',b'@check_model_inputs()\n',1)
assert (C/'compat-4.57.3/configuration_minimax_m2.py').read_bytes()==(S/'configuration_minimax_m2.py').read_bytes()
old_caches=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1']:
 rows=read(R/'research'/batch/'cache-file-index.json')
 for x in rows:assert sha(R/x['path'])==x['sha256']
 old_caches.append({'batch':batch,'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in old_caches)==544
assert not git('diff','--name-only','--','docs','tests','labs','research/minimax-m2-primary-v1').strip()
files=list((R/'docs/zh-cn').rglob('*.md'));assert len(files)==307
links=[];content=[]
for name in ['model-candidate.md','paper-candidate.md','experiment-design.md']:
 p=D/name;t=p.read_text(encoding='utf8');sections=len(re.findall(r'^## ',t,re.M));answers=t.count('<details>');assert sections==8 and answers==(0 if name=='experiment-design.md' else 6)
 for href in re.findall(r'\]\(([^)]+)\)',t):
  if re.match(r'https?://',href):continue
  target=(p.parent/href.split('#')[0]).resolve();assert target.exists(),(p,href);links.append({'from':p.relative_to(R).as_posix(),'href':href,'target':target.relative_to(R).as_posix()})
 content.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'sections':sections,'answers':answers})
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
for p in D.rglob('*.json'):read(p)
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'Pinned M2 remote code/config/template/token metadata and5English guides;23blog media;bounded CPU behavior and compatibility audit;candidate corrections.','fixed_github':'2e575efec12773cdc5d811341089512452bfb468','fixed_HF':'757303d492a50514c312788b5247a4f696a4c6a3','complete_source_files':9,'source_line_counts':read(D/'runtime.json')['source_line_counts'],'model_line_count_correction':'707 actualfile;697 old class-ending bound;old records retained','media_actually_viewed':23,'media_duplicate':1,'media_promotional':2,'CN_translation_code_mappings':4,'CN_prose_read':False,'new_Datawhale_credit':0,'new_paper_full_read_credit':0,'new_entire_family_latest_survey':False,'runtime':read(D/'runtime.json')['versions'],'model':{'raw_source_unmodified':True,'raw_attempts':1,'raw_completed':0,'raw_exit':1,'compat_change':'one decorator call only in ignored newcopy','compat_completed_forwards':8,'backward_calls':1,'optimizer_steps':0,'tiny_parameters':14640,'finite_gradient_tensors':45,'raw_result_sha256':sha(D/'model-check-v1/results.json'),'compat_result_sha256':sha(D/'model-compat-v2/results.json'),'guide_4_57_1_source_function_read':True,'guide_4_57_1_environment_executed':False,'full_weight_or_FP8_or_MTP_backend_executed':False},'template':{'initial_harness_relative_path_failure_retained':True,'v2_cases':16,'v2_expected_rejections':3,'rendered_outputs':13,'BPE_tokenization_executed':False,'result_sha256':sha(D/'template-check-v2/results.json')},'guide':{'python_AST_pass':6,'python_AST_fail':1,'pure_parser_cases':14,'actual_tools_executed':0,'result_sha256':sha(D/'guide-check.json')},'metadata':{'formula_matches_tiny_parameters':True,'remote_path_parameter_total':228689748992,'reported_total_discrepancy_preserved':True,'KV196608_BF16_GiB':46.5,'measured_full_model_memory':False,'result_sha256':sha(D/'metadata-check.json')},'new_root_forward_attempts_total':9,'new_completed_root_forwards_total':8,'new_backwards':1,'new_optimizer_steps':0,'upstream_code_executed':'Reviewed pinned tiny random CPU model,template and pure parser;explicit model compatibility adaptation. No pretrained weights,API,real tools or backend service.','GPU_calls':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'new_candidates':2,'candidate_sections_each':8,'candidate_answers_each':6,'complete_experiment_design_sections':8,'local_links_checked':len(links),'formal_content':300,'navigation':7,'docs_tests_labs_unchanged':True,'site_build':False,'browser_created':False,'all_started_commands_terminal':True,'old_upstream_caches':old_caches,'new_cache_files':len(cache),'public_release':False,'full_edition_acceptance':False,'next':['Build portable queue/prefix lab from existing scalar checks and8-section design, keeping Lab137 unchanged','Run bounded tensor/request/restore checks before measuring any performance;GPU remains design by default','Integrate M2/Forge/lab formal pages and VitePress interactions with full local acceptance','All later MiniMax releases/multimodal/other families/Datawhale andcomplete first-edition public release remain']}
record='''# MiniMax‑M2：源码、消息模板与部署边界

2026-10-23，父2924701b。本批推进了实际阅读、受限执行与候选稿修订，Goal保持active；不把私有备份当整书验收。

## 实际阅读范围

固定GitHub 2e575efec12773cdc5d811341089512452bfb468、HF 757303d492a50514c312788b5247a4f696a4c6a3。远程模型707行、配置类200行、模板165行全文读完；tokenizer_config495行按完整结构化JSON读，含54条added记录。原交接写的697仅到最后类末尾，本批更正总行数，原历史文件保留。

英文工具485、Transformers90、SGLang118、vLLM116、MLX70行全部正文/代码已读。4份中译代码块与英文逐字节相同，仅做去重映射，中文正文未读。官方Transformers4.57.1仅check_model_inputs函数947–1106及版本元数据；安装版4.57.3只读对应函数947–1118与Jinja编译函数，不给整库阅读信用。详../minimax-m2-code-v1/source-reading.json。

M2首发9张、M2.1后训练14张媒体均实际查看；其中1张与前批Bench字节相同，2张为品牌图片。最后3张因一次响应完全截断后重新打开才计已读。图文存在10k仓库/PR、140kPR/变体任务统计单位差异，保留未知；CodeArena截图日期2025-12-30和preview身份保留；CISPO稳定图注明来自Meta，不算MiniMax新曲线。VIBE三层验收、OctoBench检查项CSR与整条指令ISR不同分母、缺测叉号和非全域领先均有逐图观察。详media-reading.json；被引基准/论文未因图文引用就算通读。

## 源码核查改变了哪些讲解

选择专家用sigmoid加correction bias，混合权重用未加bias的sigmoid归一化；辅助softmax正则不同于实际路由。偏置在该文件是非梯度buffer，训练更新规则另缺，不据此否定论文训练描述。Q/K在拆头前按6144/1024维归一化，RoPE只覆盖每头一半维度。完整构造/forward无MTP，小配置开关不改schema；不能推广到未审的其他后端。

模板按最后user边界保留思考，不保留所有历史；空reasoning_content会绕过嵌入think拆分。参数需dict、工具schema需包装，tool_call_id错配不能靠模板发现。后system/developer和图像项被忽略；词表有视觉标记不证明模型多模态。BOS模板200034与generation200019含义不同，EOS200020一致；tokenizer40960000不能充当模型196608以上能力证据，未读BPE词表/运行编码器。

## 实际运行与失败

原样代码在安装Transformers4.57.3失败：1次前向入口尝试，0次完成。官方指南指定4.57.1的装饰器接口不同，已读对应固定函数，未安装/运行旧版本。新ignored副本只加装饰器括号后，14640参数模型8前向/1反向/0更新通过，45参数梯度有限。因果前缀、两次KV追加、eager/SDPA、logits末端切片和CE加辅助项分别核对。最大缓存差4.470348358154297e-8；不是完整模型/FP8/MTP部署或训练结果。

模板初版因本方相对路径记录失败，保留脚本/日志/首个渲染；修resolve后16输入（13渲染/3预期拒绝）通过。7份指南Python块AST6过1缺逗号；执行3个纯解析函数的14个合成输入，确认缺字段/未知字段/错误类型可被接受，Infinity可清空整批。无API/真实工具执行。整数资源公式匹配小模型参数，完整远程路径228689748992参数与报告229.9B差异未消歧；196608长度BF16 KV数值载荷46.5GiB只是公式，非测量。

本批合计9次根前向尝试，其中8完成，1反向，0优化器。0权重下载/真实模型生成/FP8后端/MTP/GPU/DDP/云费用/新依赖/新代理。详../minimax-m2-code-v1/verification-history.md及../minimax-m2-code-acceptance-v1.json；原失败未隐藏。

## 稿件与接续点

新版model-candidate.md、paper-candidate.md各8节6题，experiment-design.md完整8节，保留旧批候选不动；加入路由、消息合同、统计分母与版本差异，链接核查通过。共享前缀张量适配/受控请求生成/五步恢复/计时/DDP仍待实现，本批8次小M2前向不能替代另一398976参数实验。

下一步用前批标准库算术和新版设计做便携Lab138（尚未创建），再正式M2/Forge页面及交互验收。正式仍300内容+7导航，docs/tests/labs未改，不重跑网站构建；544旧上游缓存逐SHA未变。其余MiniMax独立版本、多模态、其他家族、Datawhale与整书最终验收公开继续。B音频沿用户完整试听确认，全部命令终态，无浏览器/预览/代理待poll；持续私有commit/push。
'''
writes={D/'cache-file-index.json':pack(cache),D/'content-check.json':pack({'passed':True,'rows':content,'local_links':links,'old_cache_files_verified':544,'formal_content':300,'navigation':7,'docs_tests_labs_unchanged':True}),R/'research/minimax-m2-code-acceptance-v1.json':pack(accept),R/'research/reading/minimax-m2-code-v1.md':record.encode(),R/'research/manifests/minimax-m2-code-v1.json':pack({'date':'2026-10-23','parent_commit':parent,'existing_pinned_sources':sources['sources'],'new_external_sources':read(D/'media-acquisition.json')+read(D/'compat-source.json')['sources'],'reading_states':'../minimax-m2-code-v1/source-reading.json andmedia-reading.json','cache_lock':'../minimax-m2-code-v1/cache-file-index.json','local_dependency_functions':[read(D/'local-compat-source.json'),{'slice':'.references/minimax-m2-code-v1/installed-compile-jinja-template.py','sha256':read(D/'runtime.json')['template_compiler_slice_sha256']}],'upstream_snapshots_ignored_not_committed':True})}
protected=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in protected:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（M2源码与消息合同）**：2026-10-23，Goal active，父2924701b。固定模型707行（旧697为类末尾，保留历史）、配置200、模板165、token配置495结构全文与5英文指南读完；23博客媒体实际看，1重复/2品牌。详research/reading/minimax-m2-code-v1.md与minimax-m2-code-acceptance-v1.json。正式仍300+7。
>
> **新证据**：sigmoid+bias选专家、未加bias权重；QK拆头前norm；固定HF路径无MTP，不能推广后端。模板最后user边界/工具ID缺校验/BOS200034对generation200019明确；4中译仅代码映射未读正文。M2.1图文数据量单位冲突/CSR与ISR/历史榜单和Meta图归属保留。
>
> **实际运行**：原样4.57.3失败1前向尝试/0完成；4.57.1官方函数接口已读未运行。新副本仅补装饰器括号，14640参数8前向1反向0更新、45梯度有限。模板修本方路径后16例13渲染3拒绝；解析器14合成输入，指南AST6过1缺逗号；资源整数公式核对。无完整权重/FP8/MTP后端/API/工具/GPU/DDP/费用/依赖/代理。所有失败原样保留。
>
> **直接下一步**：research/minimax-m2-code-v1新版两候选各8节6题与完整8节实验设计；用前批check-forge.py做便携Lab138（尚未创建），实现请求/祖先mask/原样本loss与有界张量/恢复，随后正式M2/Forge/实验页面与交互。此批小M2检查不等共享前缀实验完成。全部后续MiniMax/多模态/家族/Datawhale/整书范围继续。
>
> **收尾**：544旧缓存SHA未改，docs/tests/labs不动，无网站构建/浏览器/预览/代理待poll，所有命令终态；B音频沿用户确认。首LF/12558B尾/日志前缀/其他家族保护；持续私有commit/push，不提前公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:]
assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 M2源码、消息模板与版本兼容审校

父2924701b。模型707行/配置200/模板165/token配置495结构与5英文指南全文，23媒体实际看（1重复2品牌），4中译仅代码映射。原样模型4.57.3失败1前向入口，指南4.57.1函数接口已核未运行；一处装饰器副本适配后14640参数8前向1反向0更新、45梯度有限。模板本方路径失败保留，修后16例13渲染3预期拒绝；指南AST6过1缺逗号、14纯解析合成例；元数据/参数/KV整数公式核对。0完整权重/生成/FP8/MTP后端/GPU/DDP/API/工具/费用/依赖/代理，无新论文或Datawhale信用。

两新版候选8节6题、完整8节实验设计和引用通过；修路由选择/权重、QKnorm、固定路径MTP缺失、历史思考边界与tool ID校验、BOS入口、博客统计分母/归属/数据量冲突。正式仍300+7、docs/tests/labs未改、544旧缓存SHA未变，未构建网站。下一便携Lab138共享前缀/实际请求与有界张量恢复，再正式M2/Forge页面；所有后续家族/多模态/Datawhale/整书验收公开继续。全部命令终态，B音频确认沿用，历史保护，Goal active持续私有备份。详reading/minimax-m2-code-v1.md和minimax-m2-code-acceptance-v1.json。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：M2固定源码/模板/5英文指南及23媒体已读；原版本失败保留，一处兼容小配置8前向1反向0更新、16模板/14解析核查完成。新版候选与完整实验设计在minimax-m2-code-v1；下一便携Lab138与正式M2/Forge集成，共享前缀张量仍待做。正式300+7；其他版本/多模态/家族/Datawhale/整书公开全范围不变。详reading/minimax-m2-code-v1.md。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n
e=next(x for x in o['entries'] if x['name']=='MiniMax-M2');e['state']='M2_series_primary_and_pinned_code_template_guides_media_read_bounded_CPU_audit_done_portable_lab_formal_pending';e['research']['previous_primary_reading']=e['research']['reading'];e['research']['reading']='reading/minimax-m2-code-v1.md';e['research']['acceptance']='minimax-m2-code-acceptance-v1.json';e['research']['source_states']='minimax-m2-code-v1/source-reading.json';e['research']['code_status']='707line model/config/template/token config and5English guides read;raw4.57.3 fail plus one-change tinyCPU pass;no full weights/MTP backend';e['research']['candidate_model']='research/minimax-m2-code-v1/model-candidate.md';e['research']['candidate_paper']='research/minimax-m2-code-v1/paper-candidate.md';e['research']['experiment_design']='research/minimax-m2-code-v1/experiment-design.md';e['pending']='Portable queue/prefix tensor lab and formal M2/Forge integration;all later MiniMax family releases/multimodal remain'
e=next(x for x in o['entries'] if x['name']=='MiniMax-M2.1');e['state']='2026-01-22main_text115lines_and14media_read_with_grain_scaffold_attribution_caveats;separate_release_code_pending';e['media_reading']='minimax-m2-code-v1/media-reading.json'
o['state']='MiniMax01_M1_formal_done_M2_primary_code_media_read_portable_lab_formal_remaining_family_pending';o['next']='继续minimax-m2-code-v1新版完整设计的便携Lab138、正式M2/Forge页面与交互验收；其余版本、多模态、其他家族/Datawhale和整书完整公开范围不变。';o['reading_records'].append('reading/minimax-m2-code-v1.md');o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_upstream_cache_files_unchanged':544,'formal_docs_tests_labs_unchanged':True})
for p,data in writes.items():p.write_bytes(data)
print(json.dumps({'passed':True,'read_sources':9,'media':23,'local_links':len(links),'new_cache_files':len(cache),'old_cache_unchanged':544,'formal_content':300,'navigation':7,'goal':'active'}))
