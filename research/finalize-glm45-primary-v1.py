"""Finalize this bounded primary-reading, draft and CPU checkpoint; keep the full goal active."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/glm45-primary-v1'
read=lambda p:json.loads(p.read_bytes())
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()
assert parent=='d0924022c1e74751e20e3dcaa36aa80386c0601d'
checks={name:read(O/file) for name,file in [('primary','primary-check.json'),('gradients','gradient-check-v1/report.json'),('static','static-v2/report.json')]}
assert all(r['passed'] for r in checks.values())
manifest=read(R/'research/manifests/glm45-primary-v1.json')
for row in manifest['cache_inventory']:
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
for row in checks['static']['rows']:assert sha((R/row['file']).read_bytes())==row['sha256']
lab=R/'labs/129-glm45-reward-gradients'
for name,digest in checks['gradients']['scientific_files_unchanged'].items():assert sha((lab/name).read_bytes())==digest
old={name:(O/'before'/name).read_bytes() for name in ['HANDOFF.md','research/model-source-inbox.json','research/implementation-log.md','research/first-edition-remaining-20261021.md']}
for name,b in old.items():assert (R/name).read_bytes()==b,name
tail=old['HANDOFF.md'][-12558:]
assert sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
target=R/'research/glm45-primary-acceptance-v1.json';assert not target.exists()
inbox=read(R/'research/model-source-inbox.json')
def find(obj):
    if isinstance(obj,dict):
        if obj.get('family')=='GLM':return obj
        for v in obj.values():
            match=find(v)
            if match is not None:return match
    elif isinstance(obj,list):
        for v in obj:
            match=find(v)
            if match is not None:return match
family=find(inbox);assert family is not None
assert not any(x['name']=='GLM-4.5 and Air' for x in family['entries'])
family['entries'].insert(4,{'name':'GLM-4.5 and Air','url':'https://arxiv.org/abs/2508.06471v1',
 'state':'full_26_pages_13_figures_12_tables_read_fixed_release_scopes_two_drafts_lab129_CPU_and_future_design_not_formal',
 'paper_draft':'research/glm45-primary-v1/paper-candidate.md','model_draft':'research/glm45-primary-v1/model-candidate.md',
 'lab':'labs/129-glm45-reward-gradients','source_manifest':'manifests/glm45-primary-v1.json','acceptance':'glm45-primary-acceptance-v1.json',
 'unread':'blog article body (HTTP200 JS shell only), linked README images, remaining code/helpers/Slime, weights/tokenizer payload, modern GLM and visual report bodies',
 'visual_report_entry_metadata_only':'https://arxiv.org/abs/2507.01006v6'})
family['state']='original_glm_glm130b_chatglm_formal_done_glm45_primary_two_drafts_lab129_ready_for_formal_modern_and_visual_pending'
family['next']='先将GLM4.5论文/模型两稿与Lab129接三正式页，制作奖励均值/归约/环境mask交互、可迁移包并验收。26页13图12表、19文件范围和CPU实验完成本批检查，博客只取得JS壳。然后继续GLM-V最新v6、其他现代GLM与完整其他家族；旧Datawhale七条只对账不重授信用。Lab129六次RL/49152四类采样全为设计，完整全书目标继续。'
family['reading_records'].extend(['reading/glm45-primary-v1.md','reading/glm45-v1-pages.jsonl','reading/glm45-primary-files-v1.jsonl'])
family['last_checked']='2026-10-22'
b=(json.dumps(inbox,ensure_ascii=False,indent=2)+'\n').encode('utf-8');prior=old['research/model-source-inbox.json']
if prior.count(b'\r\n')==prior.count(b'\n'):b=b.replace(b'\n',b'\r\n')
(R/'research/model-source-inbox.json').write_bytes(b)
name='research/first-edition-remaining-20261021.md';s=old[name].decode('utf-8')
a='> 本表2026-10-21续更：ChatGLM历史模型/带读/Lab128三页、KV分组/预算两交互及v1包完成本批有界验收；跨页搜索锚点因异步布局偏移已在该组件修复，仍需全站总审。当前276内容+7导航，下一现代GLM原报告/视觉分支；下列历史台账/十包盘点计数保持原版本范围。'
b='> 本表2026-10-22续更：GLM-4.5报告26页/13图12表、固定发布物范围、两篇制作稿与Lab129 CPU/单至四GPU训练设计完成本批检查，尚未接站，仍276内容+7导航。下一三正式页/奖励归约互动/读者包，再GLM-V最新v6等现代分支；下列历史台账/十包盘点计数保持原版本范围。'
assert s.count(a)==1;s=s.replace(a,b,1)
a='下一项继续0414/4.1V、现代GLM-5原报告与视觉等分支，先核旧阅读，不用已读现代README代替报告。'
b='下一项将GLM-4.5论文/模型制作稿和Lab129接成三正式页、奖励均值/两种归约/环境mask互动和可迁移包，再做网页验收（reading/glm45-primary-v1.md）。本批原报告26页13图12表实际读完；19文件=13全文1区段5重复，7旧Datawhale条目仅对账；CPU每次14目标反向/标量更新，合三成功运行42次，0语言模型/GPU。未来3SFT/6RL及49152四类采样均为设计。之后继续GLM-V v6、0414、现代GLM-5和视觉等分支，不用博客JS壳或README代替原报告。'
assert s.count(a)==1;s=s.replace(a,b,1);(R/name).write_bytes(s.encode('utf-8'))
insert='''

> **最新续作定位（GLM-4.5原文、两稿与Lab129）**：2026-10-22，Goal active，父d0924022。2508.06471v1的26页/13图12表实际读完，18PNG实看；19文件=13全文/1区段/5重复，旧Datawhale七条仅对账。论文/模型各8节6答案，论文4公式；Lab129 CPU与完整单至四GPU训练设计完成本批检查，尚未正式接站。见research/reading/glm45-primary-v1.md和glm45-primary-acceptance-v1.json。
>
> **实际检查**：30HTTP全成功、79缓存SHA、26页与19文件范围；原创6种输入14目标，三成功CLI（仓库外2）共42反向/42标量更新，12预期拒绝，五科学原件未变。独立解析/有限差分/自动求导一致，5Markdown4严格公式24本地链接/283目录通过。0模型训练/分词/文本采样/GPU/权重/新依赖/站点build/browser，不重算旧256测试。
>
> **关键限定**：p10印刷中心化奖励平均恒零且缺theta依赖，不判作者实际训练无效；原创梯度sequence+0.125/token−0.0625展示归约可反向，非GLM复现。模型92/46主层另1MTP，参数口径排嵌入输出，Q宽12288不等于d，Air无QK norm；读到的4.54普通前向不调用MTP。图1与表3/5的Air分数差异保留，Avg@k/调用成功/累计token分母分开。
>
> **未完成**：博客200仅598B JS壳，正文未读；GLM-V2507.01006v6只核元数据摘要，PDF未读。模型卡MIT声明与代码Apache/论文CC-BY分开，四模型清单无独立LICENSE。现代4.6/4.7/5、视觉、其他代码/媒体与全书范围仍在。3SFT/6RL/240RL更新及49152四类采样均仅设计，另有SFT验证/固定批次/OOD成本；执行器/环境锁未建。
>
> **直接下一步**：两稿与Lab129接三正式页，奖励中心化/归约/环境mask交互，可迁移包，再build/桌面手机/搜索锚点/阅读功能/下载验收。正式仍180课程/22模型/34带读/39实验/1资源=276内容+7导航。之后GLM-V最新v6和其他现代家族；不重复授已读原文或七旧记录信用。
>
> **收尾**：无浏览器/预览/待poll，无新代理/收费；B完整听核沿用。首LF/历史12558B/实施日志原前缀保持，上游ignored，私有持续commit/push。Inter/大chunk/其他异步组件锚点/TTS词窗等整书余项保留，Goal不可complete。
>
'''.encode('utf-8')
before=old['HANDOFF.md'];first_lf=before.index(b'\n')+1
(R/'HANDOFF.md').write_bytes(before[:first_lf]+insert+before[first_lf:])
assert (R/'HANDOFF.md').read_bytes().endswith(tail)
append='''

## 2026-10-22：GLM-4.5报告全文、固定发布物两稿与Lab129

父d0924022c1e74751e20e3dcaa36aa80386c0601d。2508.06471v1全文26页13图12表（18页18PNG实际看，包括跨页图和p10公式）；19文件台账13全文1区段5重复，固定repo170f20b2、四HF发布与Transformers4.54.0@3fd456b2，7旧Datawhale条目只对账。30HTTP均200、79缓存SHA核回；博客只得598B JS壳不算正文，GLM-V最新v6元数据摘要不算PDF已读；引用论文标题不授正文信用。论文CC-BY4.0、代码Apache2.0、模型卡MIT声明分别记，四HF清单无独立LICENSE。

两稿各8节6答案，论文4公式。解释MoE计算专家与领域训练分支、23.1T阶段/重复曝光、Base预训练末点与含指令midtraining的区别；Q宽12288、Air QK norm关闭、MTP字段与所读HF普通前向分开。router选择加偏置而混合取原分数；模板旧思考清理、non-special标签、结束ID与工具边界逐项核。当前README/requirements/示例已转向4.7，不能当4.5运行锁。原API示例漏tools和固定call ID等只静态核，不执行其请求。

p10印刷奖励减组均值再均值恒零、缺显式theta联系，只指出目标定义不足，不断言原训练无效。小模型RL图保范围：难题和采样16→512同变、长度已有64KSFT、token归约不等于等成本加速。图1Air代理55.2/编码41.5与表3/5的55.7/43.8差异未解；AA与raw均值、Avg@k/pass@k、工具调用/任务成功、累计token/窗口、精选翻译/一般能力分清。稿内MMLU错误引用定位最终核为p17。

Lab129原创标量Bernoulli CPU机制6种输入14目标，每次14反向/14标量更新；标准一次+仓库外两次共42，语言模型/分词/采样/GPU全0。sequence梯度+.125、token−.0625，正确mask插入环境占位不变，错误纳入−31/56与−.5；等长、全零/全一、反奖励对照，独立解析/有限差分/自动求导通过。12拒绝/原结果不覆写/临时目录清理通过，五科学原件未改。

后续设计4层128宽byte模型、800/64/128数对划分、工具协议、固定批次、3SFT种子与最多6RL/240更新、单至四GPU全局分母。主训练/验证/末测/基线四类采样49152仅算术；SFT验证1920、固定批次64、OOD另计，执行器/环境锁/模型结果未建。static-v1后补具体种子、优化器、轨迹总生成上限与SFT验证成本，修维护文中科学原件计数5；static-v2最终5Markdown4公式24本地链接/283目录通过，无build/browser/旧测试重跑。

直接下一三正式页、奖励归约互动、包与网页验收，再现代GLM/GLM-V v6及全部其他家族/多模态/Datawhale/整书目标。新代理0、B听核沿用，无预览或待poll；历史HANDOFF尾12558B/首LF/实施日志前缀保持，持续私有同步，Goal active。见reading/glm45-primary-v1.md及glm45-primary-acceptance-v1.json。
'''.encode('utf-8')
(R/'research/implementation-log.md').write_bytes(old['research/implementation-log.md']+append)
assert (R/'research/implementation-log.md').read_bytes().startswith(old['research/implementation-log.md'])
acceptance={'passed':True,'date':'2026-10-22','parent_commit':parent,
 'scope':'same-author primary reading, two drafts, original CPU scalar experiment and future training design; not formal site or full family/first-edition acceptance',
 'new_full_papers':1,'paper_pages':26,'paper_figures':13,'paper_tables':12,'visually_viewed_PNGs':18,
 'file_reading_status_counts':checks['primary']['file_reading_status_counts'],'prior_records_reconciled':7,'prior_new_reading_credit':0,
 'cache_files_verified':79,'http_attempts':30,'http_successes':30,'checks':checks,
 'formal_content':276,'navigation':7,'draft_site_integrated':False,
 'successful_CPU_CLI_runs':3,'backward_calls':42,'scalar_gradient_ascent_updates':42,'outside_expected_refusals':12,
 'planned_SFT_runs':3,'planned_RL_runs':6,'planned_RL_updates':240,'planned_four_sampling_parts_total':49152,
 'planned_additional_SFT_validation_generations':1920,'planned_additional_fixed_batch_traces':64,
 'model_executor_created':False,'runtime_lock_created':False,'language_model_updates':0,'model_forwards':0,
 'tokenizer_executions':0,'sampled_responses':0,'gpu_runs':0,'weights_downloaded':0,'new_agents':0,'site_builds':0,'browser_checks':0,
 'blog_article_body_read':False,'glm_v_v6_body_read':False,
 'historical_tail_bytes':12558,'historical_tail_sha256':sha(tail),'implementation_log_original_prefix':True,
 'next':'Formalize model/paper/Lab129 with reward and reduction interactions, portable package and web acceptance; then GLM-V v6 and remaining modern models/full edition.',
 'goal_status':'active','required_visibility':'PRIVATE'}
write(target,acceptance)
print(json.dumps({'passed':True,'formal_content':276,'navigation':7,'goal_status':'active','historical_tail_preserved':True,'log_prefix_preserved':True}))
