"""Add this bounded primary batch without normalizing unrelated maintenance bytes."""
from pathlib import Path
import hashlib
import json

R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
def newline(b):return '\r\n' if b'\r\n' in b else '\n'
def ensure_before(rel):
 p=R/rel;b=p.read_bytes();assert b==(O/'before'/rel).read_bytes();return p,b

p,b=ensure_before('research/model-source-inbox.json');s=b.decode();nl=newline(b)
idx=s.index('"family": "GLM"');start=s.rfind('{',0,idx)
family,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry={'name':'GLM-V 4.1V / 4.5V / 4.6V and Flash','url':'https://arxiv.org/abs/2507.01006v6',
 'repository':'zai-org/GLM-V','revision':'933a49c79979de86cb09bf558d9beb1f10e35b76',
 'state':'full_42_pages_20_figures_3_tables_and_fixed_companions_read_two_drafts_lab130_cpu_done_formal_pending',
 'paper_draft':'research/glmv-primary-v1/paper-candidate.md','model_draft':'research/glmv-primary-v1/model-candidate.md',
 'lab':'labs/130-glmv-curriculum-sampling','source_manifest':'manifests/glmv-primary-v1.json',
 'acceptance':'glmv-primary-acceptance-v1.json',
 'reading_scope':'47 files:28 full text,3 anchor plus full diff,8 byte duplicates,8 selected metadata;3 old Datawhale metadata reconciled only',
 'unread':'README/card linked media, framework processor/model implementation, remaining verifiers/GUI/demo, 4.6V blog, source videos/document originals, weights/tokenizer payloads',
 'execution':'2 exact CPU runs,1390 binary outcomes each;zero model/GPU/tokenizer calls;GPU experiments design only',
 'next':'GLM-V three formal pages, interactions, portable lab package and bounded browser acceptance; then modern GLM and all remaining families'}
i=next(i for i,v in enumerate(family['entries']) if v['name']=='GLM-5 series primary entry')
family['entries'].insert(i,entry)
family['state']='original_glm_glm130b_chatglm_glm45_formal_done_glmv_primary_done_formal_pending_other_modern_pending'
family['next']='GLM-V v6全文/20图3表、固定五型号发布物与奖励选段已读，Lab130两次精确CPU、两候选稿完成；下一GLM-V三正式页/互动/包/浏览器有界验收。保留4.6博客/处理器实现及其他现代GLM/全部家族/多模态/Datawhale/整书总验收；不重复计旧3篇全文，GPU仅设计。'
family['reading_records']+=['reading/glmv-primary-v1.md','reading/glmv-v6-pages.jsonl','reading/glmv-primary-files-v1.jsonl']
family['last_checked']='2026-10-22'
fragment=json.dumps(family,ensure_ascii=False,indent=2).splitlines()
replacement=nl.join([fragment[0]]+['    '+line for line in fragment[1:]])
p.write_bytes((s[:start]+replacement+s[end:]).encode())
assert json.loads(p.read_bytes())['families']

p,b=ensure_before('research/first-edition-remaining-20261021.md');nl=newline(b);s=b.decode()
new='> 本表2026-10-22续更：GLM-V v6的42页/20图3表及固定发布物完成实际阅读，Lab130两次CPU精确穷举和两候选稿已检查；三正式页/交互/实验包与网页验收尚待接入。当前仍279内容+7导航，下一先做GLM-V正式化；全书范围与下列历史统计保持。'
old=s.splitlines()[2];assert old.startswith('> 本表2026-10-22续更：')
s=s.replace(old,new,1)
old='下一项GLM-V2507.01006v6原报告与4.1V/4.5V/后续视觉分支，先核旧阅读，然后其他现代GLM/GLM-5及全部家族。'
new='下一项GLM-V三正式页、交互与Lab130包的有界验收；v6 42页/20图3表、47文件读态和3旧Datawhale对账见reading/glmv-primary-v1.md。两候选稿与20组合/1390结果的CPU程序已做两次一致复算，视觉模型训练仍仅设计；之后其他现代GLM/GLM-5及全部家族。'
assert s.count(old)==1;s=s.replace(old,new,1);p.write_bytes(s.encode())

p,b=ensure_before('research/implementation-log.md');nl=newline(b)
append='''

## 2026-10-22 GLM-V v6原文、固定发布物与Lab130（父c9a96e7d）

- 完成42页印刷文字（含参考/作者/附录片段）、23页PNG实看覆盖20图3表；源视频/文档原件不扩信用。48 HTTP200来源，118缓存文件ignored，p1字体警告/Web工具PDF体积上限保留。
- 固定GLM-V@933a49c7与五HF版本，47文件=28全文/3锚点全diff/8字节去重/8元数据；3旧Datawhale仅SHA对账。论文CC-BY4.0/仓库Apache2.0/HF卡MIT分别记，代码权重未复制。
- 两候选稿各8节6答案，论文4公式，30个本地链接核；目录仍279内容+7导航。逐行表2核42行胜28对正文29疑点、图6全部25格核混合最佳3/5；上下文/停止ID/token标志与OCR边界写实。
- Lab130标准库精确算术两次CLI（第二次仓库外工作目录），每次20组合1390二元结果共2780，输出SHA 4ba56282c98c5e026799ca86b1a420b5b6ed886f065174cbfa44891ea3c57802一致。目标8/q7/8，尝试10凑齐概率.8804978468、11为.9610311864；EMA顺序/q0和领域/评测/DP分母核。
- 视觉训练完整设计512拟制图/3臂×3种子/24轮，上限119808主序列与61341696新token，其他探测额外成本另列；数据/GPU训练器与全部模型运行尚未实现。0模型前向反向/分词/随机采样/GPU/新依赖/收费/新代理，不重问B听核。
- 未改前端，无站点构建/浏览器/监听进程。下一GLM-V正式三页/互动/包/网页有界验收，再其他现代GLM和全家族/多模态/通读/整书总验收。首LF插入/HANDOFF尾12558B与旧日志前缀保护，持续私有commit/push，Goal active不可complete。
'''.replace('\n',nl)
p.write_bytes(b+append.encode());assert p.read_bytes().startswith(b)

p,b=ensure_before('HANDOFF.md');nl=newline(b);first=b.index(b'\n')+1
insert='''

> **最新续作定位（GLM-V原文与Lab130）**：2026-10-22，Goal active，父c9a96e7d。报告2507.01006v6的42页文字/23PNG/20图3表已读；GLM-V@933a49c7和五型号固定发布物完成采用范围核对。见research/reading/glmv-primary-v1.md、glmv-primary-acceptance-v1.json。两稿各8节6答案/论文4公式，尚无新正式页，仍279内容+7导航。
>
> **阅读与疑点**：48来源HTTP200，118缓存ignored；47文件=28全文/3全diff/8字节重复/8元数据，旧3篇Datawhale只SHA对账。表2严格胜28对正文29、图6混合最佳3/5、表2/3分数差异均留原值；4.6Flash旧EOS151348与新词表code_middle静态错配，不称已触发运行失败。OCR空串/box边界仅静态，未执行上游。
>
> **实验范围**：Lab130两次CPU精确CLI，每次20组合1390结果共2780；仓库外cwd重跑同SHA 4ba56282c98c5e026799ca86b1a420b5b6ed886f065174cbfa44891ea3c57802。目标8/q7/8，10尝试仅88.05%凑齐、11约96.10%。含EMA顺序/q0/领域覆盖/评测分母/DP分母；512图/9训练run/119808主输出与61341696新token均为设计，0模型训练/分词/随机rollout/GPU/费用/依赖/新代理。
>
> **直接下一步**：GLM-V模型/带读/Lab130三正式页、交互和便携包的有界验收；处理器源码仅按实际采用继续核，4.6博客/外链媒体/剩余verifier/源视频财报仍未读。之后现代GLM/GLM5及全部其他家族、多模态、Datawhale正文Notebook练习媒体和整书总验收；不以草稿或私有push当首版完成。
>
> **收尾与历史**：本批无前端变更，不重跑全站构建，无浏览器/服务/待poll。旧GLM45 262测试与网页证据沿前批；B完整听核沿用户确认。原HANDOFF首LF后插入且尾12558B保留、实施日志旧前缀保留；私有持续commit/push，完整验收前不公开，Goal不可complete。
>
'''.replace('\n',nl)
p.write_bytes(b[:first]+insert.encode()+b[first:])
assert p.read_bytes()[-12558:]==b[-12558:]
assert sha(p.read_bytes()[-12558:])=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
result={'preserved_handoff_tail_bytes':12558,'tail_sha256':sha(b[-12558:]),
 'log_old_prefix_preserved':True,'source_inbox_only_glm_object_changed':True,
 'after_sha256':{rel:sha((R/rel).read_bytes()) for rel in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']}}
(O/'maintenance-checks.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(result,ensure_ascii=False))
