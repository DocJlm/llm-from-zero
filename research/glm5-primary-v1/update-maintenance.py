from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
paths=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in paths:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name

p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1
assert sha(old[-12558:])=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
addition='''

> **最新续作定位（GLM-5原文与Lab131）**：2026-10-22，Goal active，父1a771d23。2602.15763v2的40页印刷文字、26PNG/13图13表实际读；两个固定发布物与slime目标区段完成采用范围核。两稿各8节6答案、带读4公式，尚未接正式站，仍282内容+7导航。见research/reading/glm5-primary-v1.md及glm5-primary-acceptance-v1.json。
>
> **实际范围**：26来源HTTP200、149缓存ignored；24文件=7全文/2锚点完整diff/1完整结构diff/3区段/5重复/6元数据，旧3篇Datawhale只对账。原图纠正ToolCall图例，78主层对正文80、40层对41字符布局串、卡/论文分数差异保留；不伪补作者实现。
>
> **实验**：Lab131三成功CLI（仓库外cwd一次）、3预期拒绝，共480标量反向/更新、360有限差分；结果SHA 98883f1bb898d686d24e2d49d555be5ea59bca9ae2ecc04f72eca6905c906092一致。相同前向log(.1)，停止权重求导梯度+.9，字面乘积−1.1723266；另核token/版本/补组。首轮展示warning修v2、原件保留。0模型/分词/随机采样/GPU/费用/依赖/新代理。
>
> **后续设计与直接下一步**：原创4寄存器任务2048键、3SFT/9RL run、41952主采样/10739712新token上限全为设计，数据与训练器未实现。下一两稿/Lab131接三正式页、目标梯度与轨迹互动、便携包/build/浏览器有界验收；然后GLM5后续演进与其他全家族、多模态、Datawhale/Notebook/练习/媒体/整书总验收，不缩减范围。
>
> **收尾**：本批无前端变更，不重跑旧271测试/build/browser；无预览/待poll，B完整听核沿用。首LF插入/尾12558B与实施日志前缀保留。私有持续commit/push，首版完整前不公开、不启Pages，Goal不可complete。
>
'''.replace('\n','\r\n').encode()
p.write_bytes(old[:n]+addition+old[n:]);assert p.read_bytes()[n+len(addition):]==old[n:]

p=R/'research/implementation-log.md';old=p.read_bytes()
addition='''

## 2026-10-22 GLM-5原文、固定发布物、两候选稿与Lab131

父1a771d23。40页印刷文字/26PNG覆盖13图13表已读，24文件7全文/2完整diff/1结构diff/3区段/5重复/6元数据，26HTTP200与149缓存SHA。旧三Datawhale只对账，无新全文信用；十月slime不冒充二月训练锁。源图纠正ToolCall图例；80对78主层、41字符对40层布局、卡/论文分数与BSR聚合差异均保留，未改上游。

两稿各8节6答案，带读4公式，LabREADME六节与完整CPU至四GPU设计；5Markdown/23本地链接/4严格公式通过，目录仍282内容+7导航。Lab131三次成功CLI（外部含中文空格cwd一次）共480标量反向/更新、360有限差分，3非法/重复输出拒绝；结果SHA一致。原requires_grad展示警告以detach修复，v1脚本与结果保留。原图文件名补零和41字符断言发现的失败按过程记录，不篡改源数据。

目标示例同值但梯度+.9与−1.1723266；硬mask/PPO/CISPO和实际采样概率语义分开；token同文异ID、最旧版本、补组改变权重均有CPU证据。完整训练2048键/3SFT/9RL/41952主采样及10739712新token均仅设计，数据/执行器未建。模型前向训练/分词/随机rollout/GPU/费用/新依赖/新代理0，不重问B听核。

下一正式三页/交互/便携包和有界浏览器验收，再其他GLM/家族/多模态/通读/全书验收。本批无正式前端改动，不重跑旧271测试与build，无浏览器/服务/待poll。HANDOFF尾12558B/旧实施日志前缀保留，私有持续备份，Goal active。详reading/glm5-primary-v1.md及glm5-primary-acceptance-v1.json。
'''.replace('\n','\r\n').encode()
p.write_bytes(old+addition);assert p.read_bytes().startswith(old)

p=R/'research/first-edition-remaining-20261021.md';b=p.read_bytes();n=b.index(b'\n')+1
added='\r\n> 2026-10-22继续：GLM-5 v2原报告40页/26PNG及选定发布物、Lab131和两候选稿完成本批研究；正式仍282内容+7导航。下一三页/交互/便携包验收；5.1/5.2/5.3及全书其他范围继续。详reading/glm5-primary-v1.md。以下较早“下一GLM-5报告”是上一批定位，已由本条推进。\r\n'.encode()
p.write_bytes(b[:n]+added+b[n:])

p=R/'research/model-source-inbox.json';raw=p.read_bytes();s=raw.decode('utf-8');nl='\r\n' if '\r\n' in s else '\n'
marker=s.index('"family": "GLM"');start=s.rfind('{',0,marker);obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
old_obj=json.loads(json.dumps(obj));entry=next(x for x in obj['entries'] if x['name']=='GLM-5 series primary entry')
entry['state']='GLM5_v2_full_paper_and_selected_companions_read_two_drafts_lab131_CPU_done_formal_pending_later_series_incomplete'
entry['technical_report_read']='https://arxiv.org/abs/2602.15763v2';entry['prior_entry_state']={'technical_report_identified_not_read':entry.pop('technical_report_identified_not_read')}
entry.update(paper_draft='research/glm5-primary-v1/paper-candidate.md',model_draft='research/glm5-primary-v1/model-candidate.md',lab='labs/131-glm5-async-credit',source_manifest='manifests/glm5-primary-v1.json',acceptance='glm5-primary-acceptance-v1.json',reading_scope='40 printed pages,26 original PNGs,13 figures13 tables;24 file scopes;3 previous Datawhale articles reconciled only',execution='3 CPU scalar runs,480 backwards and updates;no model/tokenizer/GPU;complete future training design only',unread='later5.1/5.2/5.3 original reports/blogs;deployment recipes/media/full Slime and model backend;no weights or tokenizer payload')
obj['state']='historical_through_glmv_formal_done_glm5_primary_done_formal_pending_later_modern_incomplete'
obj['next']='GLM5两稿/Lab131接三正式页、互动和便携包，再build/浏览器有界验收；后续5.x与其他家族、多模态、Datawhale正文Notebook练习媒体/整书总验收继续。4.6博客/完整视觉processor等旧缺口保留。'
obj['reading_records']+=['reading/glm5-primary-v1.md','reading/glm5-primary-pages-v1.jsonl','reading/glm5-primary-files-v1.jsonl']
new=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=nl.join([new[0]]+['    '+line for line in new[1:]])
p.write_bytes((s[:start]+replacement+s[end:]).encode());assert json.loads(p.read_bytes())['complete'] is False
assert s[:start].encode()==p.read_bytes()[:len(s[:start].encode())]
assert p.read_bytes().endswith(s[end:].encode())
report={'handoff_historical_tail_sha256':sha((R/'HANDOFF.md').read_bytes()[-12558:]),'implementation_old_prefix_preserved':True,
 'inbox_outside_GLM_object_unchanged':True,'remaining_old_body_preserved':True,'before_paths':paths}
(D/'maintenance-preservation.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(report))
