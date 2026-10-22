from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent=='1a03a222eb9c022fd765e2318ac8893391ec396b'
paper=read(D/'paper-reading.json');content=read(D/'content-check.json');sources=read(D/'source-reading.json');arithmetic=read(D/'arithmetic-v1/results.json');reconcile=read(D/'source-reconciliation.json');meta=read(D/'release-metadata.json')
assert paper['text_pages_read']==35 and len(paper['visual_pages_viewed'])==18 and content['passed'] and arithmetic['passed'] and reconcile['passed']
for x in paper['rows']:assert sha(R/x['text_path'])==x['text_sha256'] and x['text_read']
for x in content['rows']+sources:assert sha(R/x['path'])==x['sha256']
assert sha(C/'series-v2.pdf')==paper['paper_sha256'] and not Path(content['outside_path']).exists()
assert not subprocess.check_output(['git','diff','--name-only','--','docs','tests','labs'],cwd=R).strip()
old_caches=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1']:
 rows=read(R/'research'/batch/'cache-file-index.json')
 for x in rows:assert sha(R/x['path'])==x['sha256']
 old_caches.append({'batch':batch,'files_unchanged':len(rows)})
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active','previous_goal_turn':'progress','scope':'M2-series v2 full text with all figures/tables/equations, bounded M2 release/config and two blog bodies; original scheduling/prefix arithmetic and teaching candidates. Code/guides/blog media/formal integration remain pending.','paper':{'version':'2605.26494v2','bytes':(C/'series-v2.pdf').stat().st_size,'sha256':sha(C/'series-v2.pdf'),'text_pages_read':35,'PNG_pages_actually_viewed':paper['visual_pages_viewed'],'figures':10,'tables':4,'numbered_equations_visually_checked':10,'v1_reading':'71line extracted-text difference only;no new full-read credit;technical text equal aside version line/contributors','unmapped_extraction_pages':[17,18],'unmapped_reconciled_by_PDF_visuals':True},'release':{'github':meta['github']['sha'],'HF':meta['huggingface']['sha'],'readme_body_lines':[49,191],'README_chart_viewed':True,'HF_card_body_mapped':True,'license_config_generation_read':True,'blog_main_text_lines':[48,115],'blog_media_pending':23,'remote_model_AST_and_keywords_only':True,'remote_code_full_read':False,'templates_and_deployment_guides_read':False},'source_count':len(sources),'cache_files':len(cache),'new_paper_full_read_credit':1,'new_Datawhale_credit':0,'new_current_entire_family_survey':False,'arithmetic':{'successful_runs':1,'finite_scheduling_configurations':1215,'closed_loop_lag_configurations':45,'exact_prefix_loss_gradient_cases':16,'discounted_return_cases':3,'negative_CLI_controls':2,'result_sha256':sha(D/'arithmetic-v1/results.json'),'virtual_times_not_measured_hardware':True,'scope':'Uniform scalar causal attention and analytic squared-loss derivative, not actual network training.'},'candidate_pages':2,'candidate_sections_each':8,'candidate_answers_each':6,'complete_followup_experiment_design_sections':8,'new_model_forwards':0,'backward_calls':0,'optimizer_steps':0,'GPU_calls':0,'cloud_fees':0,'new_dependencies':0,'new_agents':0,'upstream_code_execution':False,'docs_tests_labs_unchanged':True,'formal_content':300,'navigation':7,'site_build':False,'browser_session_created':False,'all_started_commands_terminal':True,'external_temp_removed':True,'old_upstream_caches':old_caches,'public_release':False,'full_edition_acceptance':False,'next':['Read pinned M2 model/configuration/chat template and adopted deployment/tool guides; verify execution paths and version mismatches','View23pending blog media and reconcile M2.1-specific claims without inventing current leaderboard status','Implement portable queue/prefix lab and complete source-backed candidates/formal integration','All later MiniMax/multimodal/other families/Datawhale and complete first-edition publication']}
record='''# MiniMax‑M2系列：固定报告、发布资料与原创算例

2026-10-23，父1a03a222；上一Goal回合有实质进展，本回合保持active。本批完成研究范围，不把候选页或来源索引当正式验收。

## 已实际读到哪里

[系列报告2605.26494v2](https://arxiv.org/abs/2605.26494v2)固定2026-07-30版本，3025414B，SHA866e92e58242b520f25a8a19107e5c54d73d9effcf9e11e02c6b651782dc6b08。35文本页逐页读完，含参考目录和贡献者；18页PNG实际查看，覆盖全部10图、4表、10编号公式。每页具体观察在../minimax-m2-primary-v1/paper-reading.json；不因渲染了35页就声称看了35张图。17/18页的6个分离代理字符未被提取器恢复，公式依据PDF图像核对。

v1为2026-05-26。两版规范化文本差异71行已读，去首行版本后至贡献者附录前的技术文本完全相同；不称PDF像素相同，不重复记v1全文。参考目录条目阅读不等于通读被引论文。

M2 GitHub固定2e575efec12773cdc5d811341089512452bfb468（2025-11-13），HF固定757303d492a50514c312788b5247a4f696a4c6a3。Git正文49-191、LICENSE、Bench图和HF配置/生成配置已读。HF卡按63行差异映射，除Transformers入口及强调格式外#Meet后正文一致；品牌SVG不计教学阅读。模型697行仅AST类目录与关键词索引，不能记源码通读。配置/模板/英文与翻译部署指南均已固定，实际源码和采用指南阅读待续。

[M2首发网页](https://www.minimax.io/news/minimax-m2)main正文48行和[M2.1后训练博客](https://www.minimax.io/news/post-training-experience-and-insights-for-agent-models)115行已读；9+14个媒体引用尚未查看。博客描述Forge四接口、多scaffold、MIS与PPO异常轨迹筛选，不能因为文字读完就称图文或内部训练器已完整核查。逐来源状态及具体观察见source-reading.json，28份外部采集物均保留URL/版本/SHA。

## 对讲解有实际影响的发现

M2改用全层注意力，不能画成MiniMax01/M1线性状态路线的简单延长。小底座MTP消融是17.8B总量/2B激活，MMLU39.8到39.7下降；滑窗在短任务有相同或更高项，长任务差异才突出。以问题跨度和工程条件解释架构选择，避免给出普遍优劣口号。

生成接口划分模型与环境后，实际请求状态可以经历删历史、改写和子代理委派。训练应保存每次真实(state,completion)，不能从最终长文本倒推。源码未核前，不把报告白盒段的backpropagate through context transformation解释成对任意离散文本变换求导。

窗口锚定最老未消费编号；W=.3N是作者经验，不是分布不变证明。前缀树先共享计算，再恢复每条样本的独立loss。相同上下文、位置、mask、权重与随机语义是等价前提；40倍仅作者系统上限，公开载荷不足，不挪作本方实测。

奖励式4无折扣、式6含gamma，baseline/alpha/beta/h的具体实现与阈值未公开。sg遗漏是乘积求导多一项，不沿用正文second-order的含混措辞。式8为工程目标描述，方差限制不能单独证明单调收敛。历史思考保留的消融段把stripping与gains接在一起，语句有歧义且缺数表，不能从一句话编数值结论。

首发topk20与后来固定卡/生成配置40不同；配置启用3MTP，但当前远程模型文件索引没有mtp字符，须后续读执行路径。HF许可元数据为modified-mit，Git文件也有附加条件，不按徽章概括成原封不动MIT。历史价格和免费期限不当当前建议。

系列表4有23项，22上升、MMLU-Pro下降3.4点；图9十一项全升不覆盖全集。AIME2025/2026、首发Terminal与2.0、GAIA103文本子集、HLE工具与无工具等分母不得混用。代码评测存在GPT采用自身Codex的scaffold例外，部分Terminal基线引用报告而非同次重跑。MLE最佳15枚/22项和三次均值66.6%不同；图10any-medal与CV-selected明显不同，时长轴又不同于简单24小时截点，没有原始数据不能擅自合并解释。

## 新完成的原创验证

check-forge.py一次成功，结果SHA95b7b50902fbd399e71dbb395c0b857b5fd536fa00c376547501634d190e6e9a。1215个五任务设置核不漏不重/不得早于完成/窗口边界/FIFO与全窗端点；45个补位队列设置核特定一条一更新合同下的N+W−2边界；16组均匀因果attention标量特征的loss/解析导数与精确有限差分相同，去重loss和错误分支mask给出反例；3种折扣回报亦核对。两项CLI负控拒绝覆盖已有结果和-O模式，临时目录已清。

八任务长短交替例中，W1/W2/W4/W8首四条短任务比例依次1/2、1/2、3/4、1。窗口只能限制偏移，不保证每批分布完全一致。闭环N8/W4的慢任务lag10依赖生成补位与更新计数合同；无限贪心消费50条后慢任务仍未消费。虚拟时间是设计输入，不是实际模型时长。

两候选各8节6答案，另完整8节后续实验设计，10处本地链接通过；设计给出固定世界分割/请求记录/三合法路径与两错误对照、三seed、全参数数值门槛、五步诊断更新/恢复、计时范围和CPU至8GPU同一全局分母。当前仅标准库算术实现；张量前缀适配器、请求生成器、诊断更新、计时及DDP待实现。不把设计当已运行的训练。

## 接续点

继续固定M2代码与模板/采用指南的全文和行为核对，重点MTP配置与实际入口、routing bias训练与推理表示、BOS/EOS来源、历史思考和工具消息。接着查看23个博客媒体，完成便携实验和正式M2/Forge页面，再覆盖M2.1/2.5/2.7等独立版本与其余家族/多模态/Datawhale/整书发布。35页报告的系列覆盖不代替各版本发布物审阅。

正式仍300内容+7导航，docs/tests/labs未改，无网站构建/浏览器/代理。本批0模型前向/反向/优化器/GPU/费用/新依赖/上游代码执行，所有命令终态，B音频沿用户确认。保留首LF/12558B历史尾/日志前缀与其他家族，持续私有备份。详../minimax-m2-primary-acceptance-v1.json。
'''
writes={D/'cache-file-index.json':pack(cache),R/'research/minimax-m2-primary-acceptance-v1.json':pack(accept),R/'research/reading/minimax-m2-primary-v1.md':record.encode()}
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（M2系列一手研究）**：2026-10-23，Goal active，父1a03a222。2605.26494v2（2026-07-30）35文本页、18PNG实际看，覆盖10图4表10式；v1仅71行差异读，技术文本除版本/贡献者相同，不重复计全文。固定M2发布README/Bench/许可及HF配置、两个博客正文；两候选各8节6题、8节完整后续实验设计。正式仍300+7。详research/reading/minimax-m2-primary-v1.md与minimax-m2-primary-acceptance-v1.json。
>
> **新证据**：M2全层attention，表格保留MTP/滑窗反例；系列MMLU-Pro下降，图9选择11项不作全局单调。首发topk20对固定卡40；3MTP配置与远程文件无mtp标识仅线索，源码尚未全文。式4/6折扣、baseline/系数、思考消融措辞、scaffold例外和MLE选点口径保留未知。许可附加条件不按MIT徽章省略。
>
> **原创算术**：check-forge.py一次成功，1215有限调度、45条件lag边界、16精确前缀loss/导数、3折扣回报；结果SHA95b7b50902fbd399e71dbb395c0b857b5fd536fa00c376547501634d190e6e9a。虚拟时间不是实测；两CLI拒绝通过、temp清理。0模型前向/反向/更新/GPU/费用/依赖/代理/上游执行。后续张量适配/计时/DDP等仍设计。
>
> **直接下一步**：读固定M2 HF模型697行、配置类/模板与采用部署/工具指南，核MTP路径、routing bias、token来源和历史协议；查看两个博客9+14待看媒体，再便携实验/正式页面。Git2e575efec12773cdc5d811341089512452bfb468；HF757303d492a50514c312788b5247a4f696a4c6a3。取得28外部文件不等已读，source-reading.json有边界。
>
> **全部剩余仍保留**：M2.1/2.5/2.7及之后独立发布物、其他MiniMax/多模态、其他家族/Datawhale与整书完整验收公开。无新Datawhale信用。全部命令终态、无预览/浏览器/代理待poll，B音频沿确认。首LF/12558B尾/日志前缀/其他家族保护；持续私有commit/push，不提前公开/启Pages/标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();i=old.index(b'\n')+1;writes[p]=old[:i]+note.replace('\n','\r\n').encode()+old[i:];assert hashlib.sha256(writes[p][-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log='''

## 2026-10-23 M2系列原报告、发布边界与原创调度/前缀算例

父1a03a222。固定2605.26494v2，35文本页含参考/贡献者、18PNG实际看（10图4表10式）；v1只读71行差异，技术文本一致不算第二次全文。Git2e575ef/HF757303d固定，README正文/Bench/许可、配置/生成配置读；HF卡正文按差异映射；两博客48/115行正文已读，23媒体待看。代码仅AST/关键词索引，部署/模板未读，不拿28采集物当通读。

两候选各8节6答案、8节完整后续实验设计与10本地链接通过。保留全层attention转向、MTP/SWA表格反例、MMLU-Pro下降、首发topk20对40、MTP配置/实际入口疑点、奖励/评测/选点不确定。原创check-forge一次成功1215调度/45lag/16精确前缀loss梯度/3折扣，SHA95b7b50902fbd399e71dbb395c0b857b5fd536fa00c376547501634d190e6e9a；两CLI拒绝/temp清。虚拟时间非实测，0模型前向/反向/优化器/GPU/费用/新依赖/代理/上游执行。

正式300+7未改，docs/tests/labs未动，未构建/开浏览器。下一M2模型/配置类/模板与采用指南实际阅读行为核查，23媒体、便携实验/正式页；所有后续家族/多模态/Datawhale/全书公开继续。所有命令终态，历史保护、其他家族不改，B音频沿确认，Goal active持续私有备份。详reading/minimax-m2-primary-v1.md与minimax-m2-primary-acceptance-v1.json。
'''
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+log.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();i=old.index(b'\n')+1;note='\r\n> 2026-10-23续更：M2系列v2原报告35文本页/18PNG（10图4表10式）与发布正文/配置研究完成此范围；1215调度/45lag/16前缀算术通过，两候选和完整后续实验设计落盘。正式仍300+7。下一固定M2源码/模板/采用指南、23博客媒体、便携实验与正式集成；其余版本/多模态/家族/Datawhale/整书公开不变。详reading/minimax-m2-primary-v1.md。\r\n';writes[p]=old[:i]+note.encode()+old[i:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';a=s.rfind('{',0,s.index('"family": "MiniMax"'));o,n=json.JSONDecoder().raw_decode(s[a:]);b=a+n;e=next(x for x in o['entries'] if x['name']=='MiniMax-M2')
e['state']='M2_series_v2_paper_and_release_body_config_read_arithmetic_candidates_done_code_media_formal_pending';e['research']={'reading':'reading/minimax-m2-primary-v1.md','acceptance':'minimax-m2-primary-acceptance-v1.json','source_states':'minimax-m2-primary-v1/source-reading.json','github':meta['github']['sha'],'HF':meta['huggingface']['sha'],'series_report':'2605.26494v2','report_text_pages':35,'report_visual_pages':18,'code_status':'AST/search only, full reading pending','candidate_model':'research/minimax-m2-primary-v1/model-candidate.md','candidate_paper':'research/minimax-m2-primary-v1/paper-candidate.md','experiment_design':'research/minimax-m2-primary-v1/experiment-design.md'};e['pending']='Pinned remote model/configuration/template/adopted guides;23blog media;portable lab and formal integration;later family scope'
assert not any(x['name']=='MiniMax-M2.1' for x in o['entries']);pos=o['entries'].index(e)+1;o['entries'].insert(pos,{'name':'MiniMax-M2.1','url':'https://www.minimax.io/news/post-training-experience-and-insights-for-agent-models','state':'2026-01-22main_text115lines_read_in_M2_primary;14media_and_separate_release_code_pending','reading':'reading/minimax-m2-primary-v1.md'})
o['state']='MiniMax01_M1_formal_done_M2_series_primary_read_code_lab_formal_and_remaining_family_pending';o['next']='继续固定M2模型/配置类/模板/采用指南与23博客媒体，核执行路径并实现便携实验/正式页；全部其余版本、多模态、其他家族/Datawhale/整书范围。';o['reading_records'].append('reading/minimax-m2-primary-v1.md');o['last_checked']='2026-10-23'
lines=json.dumps(o,ensure_ascii=False,indent=2).splitlines();rep=lines[0]+''.join(nl+'    '+line for line in lines[1:]);new=s[:a]+rep+s[b:];assert new[:a]==s[:a] and new[a+len(rep):]==s[b:];json.loads(new);writes[p]=new.encode()
writes[D/'maintenance-preservation.json']=pack({'HANDOFF_first_lf_insertion':True,'HANDOFF_tail_bytes':12558,'HANDOFF_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),'implementation_log_prefix_preserved':writes[R/'research/implementation-log.md'].startswith((D/'before/research/implementation-log.md').read_bytes()),'non_MiniMax_prefix_suffix_preserved':True,'old_upstream_cache_files_unchanged':364,'formal_docs_tests_labs_unchanged':True})
for p,data in writes.items():p.write_bytes(data)
print(json.dumps({'sources':len(sources),'cache_files':len(cache),'paper_text_pages':35,'paper_visual_pages':18,'formal_content':300,'goal':'active'}))
