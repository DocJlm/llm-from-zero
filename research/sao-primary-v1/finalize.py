from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):assert not p.exists(),p;p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
reading=read(D/'reading-summary.json');static=read(D/'content-checks.json');cpu=read(D/'cpu-checks.json')
assert reading['pages_text_read']==14 and reading['pages_png_actually_viewed']==list(range(1,15))
assert static['passed'] and static['strict_katex_formulas']==5
for row in static['rows']:assert sha(R/row['file'])==row['sha256']
for row in read(D/'cache-inventory.json'):assert sha(R/row['path'])==row['sha256']
manifest=read(R/'research/manifests/sao-primary-v1.json');assert all(x['status']==200 for x in manifest['sources'])
assert cpu['result_byte_identical'] and all(x['returncode']==x['expected'] for x in cpu['commands'])
lab=R/'labs/134-sao-credit';result=read(lab/'cpu-run-v1/results.json');provenance=read(lab/'cpu-run-v1/provenance.json')
assert sha(lab/'run.py')==provenance['script_sha256'] and sha(lab/'cpu-run-v1/results.json')==cpu['result_sha256']==provenance['results_sha256']
assert result['closed_form_cases']==972 and result['observation_invariance_comparisons']==11664 and result['invalid_input_rejections']==5
assert len(result['virtual_jobs'])==32 and result['virtual_group_wait_sum']==111
assert 18*256*32==147456 and 147456*24==3538944 and 18*4*4*2==576
assert not subprocess.check_output(['git','diff','--name-only','--','docs','labs/131-glm5-async-credit'],cwd=R).strip()
assert subprocess.check_output(['git','check-ignore','.references/sao-primary-v1/paper.pdf'],cwd=R).strip()
freeze=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(lab.rglob('*')) if p.is_file()]
assert len(freeze)==5;save(D/'lab-freeze.json',freeze)
acceptance={'parent_commit':'3f68307f0cbfc364142541a669d47216ff9abc1f','scope':'SAO v1 full primary reading, paper candidate and original Lab134 exact arithmetic; no formal-site acceptance',
 'reading':reading,'source_objects_http200':3,'ignored_cache_objects':62,'static_content':static,'cpu_portability':cpu,
 'lab_files':5,'candidate_sections':8,'candidate_answers':6,'unique_core_cases':972,'unique_observation_comparisons':11664,'virtual_jobs':32,
 'case_evaluations_two_runs':1944,'observation_comparisons_two_runs':23328,'model_calls':0,'tokenizer_calls':0,'upstream_code_executed':0,'backward_calls':0,'optimizer_steps':0,'random_rollouts':0,'GPU_calls':0,'fees':0,'new_dependencies':0,'new_agents':0,
 'planned_training_only':{'task_keys':768,'split':[576,96,96],'settings':6,'seeds':3,'runs':18,'policy_updates_per_run':256,'global_rollout_batch':32,'RL_rollout_upper_bound':147456,'new_action_token_upper_bound':3538944,'generator_and_trainer_implemented':False},
 'no_active_browser_preview_or_cpu_commands':True,'formal_content_count_unchanged':288,'navigation':7,'public_release':False,'full_edition_acceptance':False,'goal_status':'active'}
save(R/'research/sao-primary-acceptance-v1.json',acceptance)
history='''# SAO原文与原创实验过程记录

- 起点3f68307f，main与私有origin同步且工作区干净。上一goal轮为progress。
- 三个arXiv v1原始对象HTTP200；14页文字和14张PNG实际读完，6图5表。第一页Poppler字体替换警告保留且终态0；第3页layout提取含隐藏latexit/巨大空白，改看原页像素，未把截断乱码计正文通读。
- 检索返回非官方复现与功能请求，不用作作者实现证据。HTML显示的hide/GRPO区块与PDF打印内容区分；页脚Feb不是提交日。
- 初次临时python -c的引号嵌套导致SyntaxError，整段未执行；后续采用保存脚本。许可解析首轮只看HTML而未找到直接CC URL，在写台账前断言失败；补读已获取abstract中的许可链接后成功，未伪造缺失URL。
- GAE实验使用精确Fraction和闭式求和独立对照。972核心例/11664观察变体，6759种全串后mask的结果不同；两次成功CLI（含仓库外中文空格目录）结果同SHA，两个CLI拒绝和5函数合同检查通过。无神经网络/梯度/随机rollout/GPU。
- 所有等待/版本钟均虚拟tick，32事件和111额外等待不是设备计时；实际程序耗时仅在provenance。复跑不增加唯一场景数。
- 候选8节6答案5公式，四文档/七本地链接/严格KaTeX检查通过；正式docs未改，不重复报旧全站测试/build/browser为本批验收。
- 训练设计中critic额外10批明确复用预热数据，不新增采样，避免RL预算漏计；训练器/数据生成器仍未实现。
- Lab133留前批IndexPool计划，本次使用134，未覆盖其他文件。浏览器/预览未启动；原文快照ignored，维护首LF/日志前缀/历史12558B尾保护；Goal active，持续私有备份。
'''
(D/'verification-history.md').write_bytes(history.encode())
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
text='''

> **最新续作定位（SAO全文与Lab134）**：2026-10-22，Goal active，父3f68307f。2607.07508v1共14页文字/14页PNG、6图5表/37参考实际读；带读候选8节6答案5公式与Lab134原创实验完成研究批。正式仍288内容+7导航，未新增正式网页。见research/reading/sao-primary-v1.md与sao-primary-acceptance-v1.json。
>
> **实证边界**：两成功CLI各972核心例/11664观察比较，仓库外中文空格复跑同SHA；2CLI拒绝/5函数合同。32虚拟完成事件、111额外等待为tick模拟，不是吞吐。0模型/分词/上游代码/反向/优化器/随机rollout/GPU/费用/依赖/代理。Lab131只核旧结果SHA、不重跑。
>
> **采用与未知**：G1不等于batch1；观察参与状态但不当演员递推节点，loss mask不代替GAE动作链。DIS开闭边界/stopgrad未明、epsilon向端点转换、表2+2.8pp与图1标签/表格基线/在线窗口差异保留。没有压缩实现证据；论文30B成绩不当GLM5.2成绩。
>
> **设计与直接下一步**：Lab134扩展768任务键/18run/147456 RL轨迹/3538944新动作token上限全设计，生成器与训练器未实现。下一mHC原文、Flash配置迁移/缓存/视觉管线、原创IndexPool Lab133，以及SAO带读/Lab134和GLM53正式页/交互/包/浏览器；全家族/多模态/Datawhale正文Notebook练习媒体和整书验收继续，B听核沿确认。
>
> **收尾**：3HTTP200/62缓存ignored，14渲染终态0，全部CLI终态已收；没有浏览器/预览/CPU待poll。首LF/尾12558B/实施日志前缀保护，持续私有commit/push，完整首版前不公开、不启Pages、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=text.replace('\n','\r\n').encode();p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
assert hashlib.sha256(p.read_bytes()[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes()
text='''

## 2026-10-22 SAO v1全文、动作链优势与Lab134

父3f68307f。14页印刷文字/14PNG、6图5表/37参考条目实际读，3HTTP200/62缓存ignored。DIS的stopgrad和开闭边界、epsilon参数转换、GAE末项与观察状态语义、图表基线/窗口口径均记录；无上下文压缩实现来源，不把30B对照写成GLM5.2分数。旧Lab131只核SHA，无新信用。

带读候选8节6答案5公式；原创标准库Lab134两成功CLI各972核心例/11664观察比较，6759种错误递推结果不同，仓库外复跑同SHA。2CLI拒绝/5函数合同通过；32虚拟事件111等待tick不当吞吐测量。0模型/分词/上游代码/反向/训练/采样/GPU/费用/依赖/代理。四文档严格公式/结构/七本地链接检查通过。

768任务键/六设置三种子18run、147456 RL轨迹/3538944新动作token上限全设计，critic额外批复用预热数据；生成器/训练器未实现。正式288内容+7导航不变，下一mHC/Flash链路/IndexPool133及SAO134和GLM53正式集成。其余全家族、多模态、Datawhale和总验收保留。

无浏览器/预览或待poll；首LF/历史12558B尾/日志前缀保护，B音频确认沿用，持续私有备份。详reading/sao-primary-v1.md与sao-primary-acceptance-v1.json。Goal active。
'''
p.write_bytes(old+text.replace('\n','\r\n').encode());assert p.read_bytes().startswith(old)
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-22续更：SAO14页文字/14图像全文核读、带读候选/Lab134原计算与设计完成研究批；正式仍288内容+7导航。下一mHC/Flash配置缓存视觉、IndexPool133及SAO134和GLM53正式集成；全书其余范围保留，详reading/sao-primary-v1.md。\r\n'.encode()
p.write_bytes(old[:n]+add+old[n:]);assert p.read_bytes()[n+len(add):]==old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "GLM"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry=next(x for x in obj['entries'] if x['name']=='GLM-5.3 and GLM-5.3-Flash selected primary research')
entry['state']='blogs_cards_selected_code_candidate_and_SAO_full_read_done_mHC_media_full_pipeline_formal_pending'
entry['pending']='mHC,full configuration/cache/vision path,original IndexPool experiment,formal integration;unread linked media and full family scope'
entry['SAO_followup']='reading/sao-primary-v1.md'
obj['entries'].append({'name':'SAO original v1 and Lab134','url':'https://arxiv.org/abs/2607.07508v1','state':'full_14_printed_pages_and_PNGs_read_paper_candidate_original_Lab134_done_formal_pending','source_manifest':'manifests/sao-primary-v1.json','reading_record':'reading/sao-primary-v1.md','acceptance':'sao-primary-acceptance-v1.json','paper_candidate':'research/sao-primary-v1/paper-candidate.md','lab':'labs/134-sao-credit','execution':'2 original exact-arithmetic runs;972 unique core cases/11664 observation comparisons;32 virtual events;no neural/GPU/upstream code','pending':'formal page,interaction,portable package,browser acceptance;full neural and distributed training design unimplemented'})
obj['next']='mHC原文、Flash完整配置迁移/缓存/视觉管线与原创IndexPool Lab133；将SAO带读/Lab134及GLM53候选正式集成；全家族/多模态/旧新媒体/Datawhale与全书验收继续。'
obj['reading_records']+=['reading/sao-primary-v1.md','reading/sao-v1-pages.jsonl']
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=nl.join([lines[0]]+['    '+x for x in lines[1:]])
p.write_bytes((s[:start]+rep+s[end:]).encode());assert p.read_bytes().startswith(s[:start].encode()) and p.read_bytes().endswith(s[end:].encode())
save(D/'maintenance-preservation.json',{'handoff_historical_tail_sha256':hashlib.sha256((R/'HANDOFF.md').read_bytes()[-12558:]).hexdigest(),'handoff_first_LF_only_insertion':True,'implementation_old_prefix_preserved':True,'inbox_outside_GLM_preserved':True,'remaining_first_LF_only_insertion':True})
print(json.dumps({'bounded_research_accepted':True,'paper_pages':14,'lab_files':5,'formal_content_unchanged':288,'goal':'active'}))
