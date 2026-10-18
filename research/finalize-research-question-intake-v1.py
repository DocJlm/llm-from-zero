from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip();assert parent=='dae65f1c52a563df08429a8ab5cf4d6676414ed7'
current=obj('research/research-question-intake-v1/candidate-after-author-status.json');assert sha(raw(current['file']))==current['sha256']
run=obj('labs/115-research-question/results/reference-v1/validation.json');assert run['passed'] and not run['model_execution']
for item in run['sources']:
    assert sha(raw(item['path']))==item['sha256']
    assert raw(item['path'])==raw('labs/115-research-question/results/reference-v1/'+Path(item['path']).name)
assert raw('labs/115-research-question/author-cases-v1.json')==raw('labs/115-research-question/results/reference-v1/summary/input.json')
for item in obj('research/manifests/research-methods-intake-v1.json')['sources']:assert sha(raw(item['path']))==item['sha256']
ledger=obj('research/reading/research-methods-pineau-ledger-v1.json');assert len(ledger['pages'])==20 and sum(p['image_viewed'] for p in ledger['pages'])==8
assert not (ROOT/'docs/zh-cn/course/17-independent-research').exists()
marker='下方保留历史迁移记录。'.encode();tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
prefix='''> **最新续作定位（第17编起步、1701完整候选与Lab115）**：2026-10-19，Goal active，父dae65f1c。上一轮1618已正式接入，本轮转入批准的“独立研究与综合项目”，细分十单元见research/curriculum-independent-research.md。没有把研究计划登记成正式占位页，正式仍246内容+7导航。
>
> **实际新阅读**：Pineau等JMLR2021正式20页全部文字、图1—8/表1—2/附录已读，图页4/8/9/11/12/18/19/20八图实看；不是20图全看，不扩张给引用论文/问卷分析代码。NeurIPS现行清单仅采用1—2、4—8项。身份/每页具体观察见research-methods-pineau-primary-v1.md与ledger-v1.json。无Datawhale新阅读信用。
>
> **1701与Lab115**：候选28289B/SHAd6b79515ed7ae8cdd51e12f2094a45901c83cf8e9e651217923b4f33a3ce1c47，八节34小节、25公式6显示、六完整题解、2来源；ac32d1严格静态通过，e1855e/fd2b3e/30441b首次完整作者复读后仅改制作状态。fb18ff八项有限检查、一次真实CLI作者表汇总、一次已有目录拒绝，三命令；逐题差3/8与父材料差1/3，不是模型成绩。study-question仍design_only/actual_results=null。
>
> **直接下一步**：按reading/research-question-intake-v1.md补权重切换和超时/未运行两个针对性交互，再正式1701/Lab115/导航互链及生产站检查，随后1702文献证据链。不要重做Pineau全文、旧1618安装或全模型矩阵。1703—1710、模型家族/原文正式带读/Datawhale逐篇/全书验收与完整公开全部保持。B原音频听核问题仍pending、不重复问，TTS再分发审计待。
>
> **维护与运行**：上轮前缀因混合换行误插第134行，本轮已按首个实际LF移到第3行，块外原字节与历史后缀保持，repair-v1.json有证据。README数字同步246。本轮无主站build/browser、模型/权重/GPU/依赖安装/代理/云费用/公开站，无待poll。上轮本轮progress，继续私有commit/push；历史12558B固定、课程前缀、日志追加。
>

'''
def prepend(p,text):
    b=raw(p);boundary=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:boundary]+b'\n'+text.encode('utf-8')+b[boundary:])
prepend('HANDOFF.md',prefix)
prepend('research/curriculum-multimodal.md','''> **第17编已开始**：2026-10-19，父dae65f1c。1618本地正式接入已完成；第16编入口映射与仍需全书收束的范围见research/curriculum-independent-research.md。新1701完整候选、来源实读与Lab115首轮检查见reading/research-question-intake-v1.md。下方保留此前状态，不将其早期“待写”当作当前缺章。B音频听核/公开再分发审计及全书家族、原文、Datawhale仍待。上一轮前缀错位已修，历史内容不改。

''')
assert raw('HANDOFF.md').split(marker,1)[1]==tail
log='''
## 2026-10-19 — 第17编研究问题起步、Pineau原文与Lab115

父dae65f1c，上一轮progress，本轮progress。147bde/7d98ec核PROJECT批准17方向与研究范围，前文仅做元数据/标题/既有范围排重，不冒充16编全文总审。新增curriculum-independent-research十单元与三综合项目分工；正式目录仍246+7。b00422发现上轮finalizer以首个CRLF切混合换行，导致最新前缀落134行；从冻结脚本提取原块，按首个LF移至第3行，块外原字节和marker后12558B保持。原finalizer不改，repair记录保留。

turn902—904定位JMLR正式20-303与现行NeurIPS清单，b00422缓存PDF1550385B/SHA09e3ba1d及HTML，20页pypdf与PyMuPDF渲染。4abc47/e26d0b/5e20a5/e1f9fc/3c7723读全部20页文字，另实际看4/8/9/11/12/18/19/20八图页，覆盖图1—8表1—2附录；参考条目不扩为原作已读。注意关联非清单因果效应、173认领不等成功复现、p18原有ADD URL占位、误差线定义和地图无精确人数刻度。notes与逐页ledger记录范围，网页仅采用1—2/4—8。无论文代码/模型/Datawhale新信用。

新1701首稿八节34小节/六答案/25公式6显示2来源，ac32d1严格静态通过28271B；e1855e/fd2b3e/30441b完整复读及计数源码读回，无关键技术修改，只更新制作状态为28289B/d6b79515，旧首稿保留。作者八题两条件三父材料计数3/8与1/3；timeout答案标签null但端到端0，not_run给未决范围非置信区间。fb18ff Lab115八测试、一次汇总、一次目录已存在拒绝，共三实际命令；8aba31核原输出和拒绝栈，源副本SHA不变，Python3.13.7。真实研究卡design_only，不伪造模型结果。

下一步两个针对性互动与正式1701/Lab115/站点检查，再1702。无主站build/browser/新依赖/代理/权重推理/GPU/云费用/公开站，无待poll；B原听核问题pending、不重复问，TTS再分发审计待；后续主线、家族、原文、Datawhale与整书公开范围不缩。持续私有同步，历史后缀固定/课程只加前缀/日志追加。
'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode())
files=set()
for args in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:files.update(p for p in subprocess.check_output(args,cwd=ROOT).decode().split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv')) for p in files)
receipt={'parent':parent,'scope':'research direction plan, one full primary paper reading, 1701 candidate and finite Lab115 author counting; not formal chapter or whole-book acceptance','previous_turn':'progress','current_turn':'progress','goal_status':'active','candidate':current,'primary_reading':'research/reading/research-methods-pineau-ledger-v1.json','lab_validation':'labs/115-research-question/results/reference-v1/validation.json','actual_model_execution':False,'formal_content':246,'navigation':7,'site_build':False,'browser':False,'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),'pending':['targeted teaching interactions','formal1701 and Lab115 integration/site checks','1702 and remaining approved book scope','B existing listening reply and TTS redistribution audit'],'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
dest=ROOT/'research/research-question-intake-acceptance-v1.json';assert not dest.exists();dest.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files':len(files),'goal':'active','candidate_bytes':current['bytes'],'paper_pages':20,'viewed_pdf_pages':8,'lab_tests':8,'formal_content':246}))
