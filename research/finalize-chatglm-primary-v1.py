"""Save the bounded ChatGLM reading, two drafts and CPU experiment checkpoint."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/chatglm-primary-v1'
read=lambda p:json.loads(p.read_bytes())
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()
assert parent=='9f1cac35956c2853202c0c6fc6a2c375531b2aad'
reports={name:read(O/p) for name,p in [('primary','primary-check.json'),('cache','cache-check-v1/report.json'),('static','static-v3/report.json')]}
assert all(r['passed'] for r in reports.values())
manifest=read(R/'research/manifests/chatglm-primary-v1.json')
for row in manifest['cache_inventory']:
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
for row in reports['static']['rows']:assert sha((R/row['file']).read_bytes())==row['sha256']
lab=R/'labs/128-chatglm-context-budget';cpu=read(lab/'results/cpu-v2/report.json')
for row in cpu['sources']:
    b=(lab/row['name']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
    assert b==(lab/'results/cpu-v2'/row['name']).read_bytes()
old={name:(O/'before'/name).read_bytes() for name in ['HANDOFF.md','research/model-source-inbox.json','research/implementation-log.md','research/first-edition-remaining-20261021.md']}
for name,b in old.items():assert (R/name).read_bytes()==b,name
tail=old['HANDOFF.md'][-12558:]
assert sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (R/'research/chatglm-primary-acceptance-v1.json').exists()
inbox=read(R/'research/model-source-inbox.json')
def find(obj):
    if isinstance(obj,dict):
        if obj.get('family')=='GLM':return obj
        for v in obj.values():
            x=find(v)
            if x is not None:return x
    elif isinstance(obj,list):
        for v in obj:
            x=find(v)
            if x is not None:return x
family=find(inbox);assert family is not None
assert not any(x['name']=='ChatGLM to 2024 GLM-4' for x in family['entries'])
family['entries'].insert(3,{'name':'ChatGLM to 2024 GLM-4','url':'https://arxiv.org/abs/2406.12793v2',
 'state':'full_19_pages_4_figures_10_tables_read_release_scopes_checked_two_drafts_lab128_CPU_and_future_design_not_formal',
 'paper_draft':'research/chatglm-primary-v1/paper-candidate.md','model_draft':'research/chatglm-primary-v1/model-candidate.md',
 'lab':'labs/128-chatglm-context-budget','source_manifest':'manifests/chatglm-primary-v1.json','acceptance':'chatglm-primary-acceptance-v1.json',
 'unread':'linked README images/videos, remaining code and visual forward, tokenizer payloads/weights, modern 0414/4.1V/GLM5 primary studies; no model execution'})
family['state']='original_glm_and_glm130b_formal_done_chatglm_2024_glm4_primary_two_drafts_lab128_ready_for_formal_modern_family_pending'
family['next']='先将ChatGLM论文稿、2023—2024模型专题和Lab128接成三正式页，制作KV组/长度预算交互、可迁移包并验收。19页/4图10表、34文件范围记录与CPU核验已完成本批检查；现代README文字已读不等于0414/4.1V或GLM5原报告已读。随后继续现代GLM、多模态分支和完整其他家族。'
family['reading_records'].extend(['reading/chatglm-primary-v1.md','reading/chatglm-v2-pages.jsonl','reading/chatglm-primary-files-v1.jsonl'])
family['last_checked']='2026-10-21'
serialized=(json.dumps(inbox,ensure_ascii=False,indent=2)+'\n').encode('utf-8');prior=old['research/model-source-inbox.json']
if prior.count(b'\r\n')==prior.count(b'\n'):serialized=serialized.replace(b'\n',b'\r\n')
(R/'research/model-source-inbox.json').write_bytes(serialized)
name='research/first-edition-remaining-20261021.md';s=old[name].decode('utf-8')
a='> 本表2026-10-21续更：GLM-130B带读/Lab127两页、两处梯度/更新交互和v3读者包完成本批有界验收，当前273内容+7导航。直接继续官方ChatGLM、GLM-4/现代GLM-5原报告与家族专题；下列历史台账/十包盘点计数保持原版本范围。'
b='> 本表2026-10-21续更：ChatGLM报告19页/4图10表、固定发布物指定范围、两篇制作稿与Lab128 CPU/完整系统设计完成本批检查，尚未接站，仍273内容+7导航。下一项三正式页、KV组/预算交互及读者包，再继续现代GLM报告/分支；下列历史台账/十包盘点计数保持原版本范围。'
assert s.count(a)==1;s=s.replace(a,b,1)
a='下一项继续官方ChatGLM、GLM-4和现代GLM-5原报告/发布物与家族演进专题，先核既有阅读。'
b='下一项将ChatGLM论文制作稿、2023—2024 GLM家族制作稿与Lab128接成三正式页、KV组/预算交互和可迁移包并验收（reading/chatglm-primary-v1.md）。本批新增1论文全文，34文件记录分全文/完整差异/区段/重复；既有45条记录仅对账不重授信用。系统计划最多90格/90预热/270计量均未执行。随后继续0414/4.1V、现代GLM-5原报告和其他分支；不能用已读现代README代替报告。'
assert s.count(a)==1;s=s.replace(a,b,1);(R/name).write_bytes(s.encode('utf-8'))
insert='''

> **最新续作定位（ChatGLM原文、历史家族两稿与Lab128）**：2026-10-21，Goal active，父9f1cac35。2406.12793v2的19页/4图10表实际读完，10PNG实看；34文件记录=18全文+3完整基线差异+9区段+4重复，45旧记录仅对账。论文/模型两稿各8节6答案，论文4公式；Lab128 CPU和完整单/四卡系统设计完成本批检查，尚未正式接站。见research/reading/chatglm-primary-v1.md与chatglm-primary-acceptance-v1.json。
>
> **实际检查**：91缓存SHA、58HTTP（57成功/1根LICENSE 404保留）、19逐页及34文件范围；7发布配置/8缓冲摘要、仓库外2成功12拒绝。八命名uint16缓冲每次448/7168B紧凑、1792/14336B展开；v1/v2共同值一致。5Markdown/4严格公式/28本地链接与280目录通过，0站点build/browser，本批不重算旧250测试。
>
> **关键限定**：128K/1M长度8倍且KV组2→4，满长KV元素5→80GiB是16倍，不是峰值；模型与tokenizer声明不同，较小值预算是实验选择。默认ChatGLM3为8K；公开默认单轴位置与报告二维RoPE概述分开。服务0520/Air0605、开放9B/AllTools0116分清，字符/秒、IFEval四分母、裁判/加权/子集不可互换。原报告与开放源码不补猜闭源参数。
>
> **未执行/失败**：完整系统最多90格、90预热/270计量均仅设计，真实执行器/环境锁未建，0模型/分词/GPU/权重/收费。现代README文字全读但媒体未看，视觉前向/其余代码/现代报告待接。首来源检查baseline基准路径写错已修，原失败脚本/日志保留；根LICENSE 404后读取实际MODEL_LICENSE，不称无许可。
>
> **直接下一步**：research/chatglm-primary-v1/paper-candidate.md、model-candidate.md与labs/128-chatglm-context-budget接三正式页，KV组/长度预算互动、读者包、build/桌面手机/下载验收。当前仍180课程/21模型/33带读/38实验/1资源=273内容+7导航。之后现代GLM、其他家族、多模态与Datawhale/全书目标不缩减。
>
> **收尾**：无浏览器/预览/待poll；新代理0，旧B完整听核沿用。首LF/历史12558B/日志追加保留，上游ignored，持续私有commit/push。Inter/大chunk/TTS词窗再分发等整书余项继续，Goal不可complete。
>
'''.encode('utf-8')
before=old['HANDOFF.md'];i=before.index(b'\n')+1
(R/'HANDOFF.md').write_bytes(before[:i]+insert+before[i:]);assert (R/'HANDOFF.md').read_bytes().endswith(tail)
append='''

## 2026-10-21：ChatGLM原文、公开6B到2024 GLM-4家族两稿与Lab128

父9f1cac35956c2853202c0c6fc6a2c375531b2aad。2406.12793v2全文19页/4图10表，10PNG实际查看；参考作者名单完整读但不额外授其他论文全文信用。34文件记录=18全文、3已读基线完整差异、9区段、4重复；GLM4现代/历史README、3PROMPT/1M卡文字全文，指定图视频未读，配置包装与其他源码未读不补记。45既有ChatGLM/Datawhale记录仅元数据对账，新增阅读信用0。58HTTP=57成功/1根LICENSE 404保留，后读MODEL_LICENSE；91缓存SHA核回，上游ignored。

两稿各8节6答案，论文4公式。分清服务0520/Air0605、开放Base/Chat和Web0116；默认3的8K与独立32K/128K、2024与现代0414/4.1V分开。128K到1M同时8倍长度/2倍KV组，5到80GiB仅缓存元素；模型/tokenizer两声明和保守预算选择明确。首代二维位置与2/4默认单轴、特征配对/部分旋转区别、报告概述不代替闭源路径。MMLU相对比、IFEval四口径、AlignBench裁判证据、LongBench长度/方差缺口、NCB/BFCL/AgentBench/SafetyBench不同分母、字符/秒与量化取舍保留。PROMPT及模板仅研究资料，未执行其指令；代码/模型许可分开。

Lab128标准库CPU八命名uint16缓冲（非总Python分配数），紧凑448/7168B、展开1792/14336B；7配置原字段/8摘要独立核回，v1保留、v2增加V摘要和规范小端表示/预算ID，数值不变。仓库外中文路径2成功12预期拒绝，临时目录已清；合v1/v2四成功CLI，模型/分词/GPU均0。后续两模型、两输入、15模型长度组合、三轨道最多90格/90预热/270计量全为设计：worker/运行上限T+256/0.90池、单次冷启动和3次请求、实际T+255缓存、OOM/恢复、TP4 KV复制等写明。执行器与runtime-lock尚未产生，无默认大权重/云GPU/新依赖。

首次来源检查器baseline误接仓库根失败，后修为缓存根并区分blob展示URL/resolve下载URL，旧脚本/失败日志保留。5Markdown/4严格公式/28本地链接/280目录与两稿互联通过；静态v1/v2留存、v3补明系统运行条件后通过。没有sitebuild/browser或旧250测试重跑，正式仍273内容+7导航。

见reading/chatglm-primary-v1.md和chatglm-primary-acceptance-v1.json。下一三正式页、KV组/预算交互、读者包与网页验收，再现代GLM/多模态与其他全书范围。无浏览器/预览/待poll/新代理，B听核沿用；首LF/历史尾12558B/日志原前缀保留，私有持续同步，Goal active。
'''.encode('utf-8')
(R/'research/implementation-log.md').write_bytes(old['research/implementation-log.md']+append)
acceptance={'passed':True,'date':'2026-10-21','parent_commit':parent,
 'scope':'same-author primary reading, two drafts, original small CPU cache accounting and future systems protocol; not formal site, independent agent review or complete family acceptance',
 'new_full_papers':1,'paper_pages':19,'paper_figures':4,'paper_tables':10,'visually_viewed_PNGs':10,
 'file_reading_status_counts':reports['primary']['file_reading_status_counts'],'prior_records_reconciled':45,'prior_new_full_reading_credit':0,
 'cache_files_verified':91,'http_attempts':58,'http_successes':57,'checks':reports,'formal_content':273,'navigation':7,'draft_site_integrated':False,
 'named_uint16_buffers_per_canonical_run':8,'CPU_successful_runs_including_v1_v2_and_outside':4,'outside_expected_refusals':12,
 'planned_system_cells':90,'planned_warmups':90,'planned_measured_runs':270,'model_executor_created':False,'runtime_lock_created':False,
 'model_training_updates':0,'model_forwards':0,'tokenizer_executions':0,'gpu_runs':0,'weights_downloaded':0,'new_agents':0,'site_builds':0,'browser_checks':0,
 'historical_tail_bytes':12558,'historical_tail_sha256':sha(tail),'implementation_log_original_prefix':True,
 'retained_failed_check':'research/chatglm-primary-v1/primary-check-v1-failed.log','retained_old_CPU_results':'labs/128-chatglm-context-budget/results/cpu-v1/',
 'next':'Formalize paper/model/Lab128 pages, cache grouping and context-budget interactions and portable reader package; then continue modern GLM, multimodal branches and the complete first-edition scope.',
 'goal_status':'active','required_visibility':'PRIVATE'}
write(R/'research/chatglm-primary-acceptance-v1.json',acceptance)
print(json.dumps({'passed':True,'formal_content':273,'navigation':7,'goal_status':'active','historical_tail_preserved':True,'log_prefix_preserved':True}))
