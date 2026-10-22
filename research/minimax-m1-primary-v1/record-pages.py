from pathlib import Path
from html.parser import HTMLParser
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1'
notes={
1:'摘要：456B/45.9B、1M输入、40K中间阶段与80K；512H800三周和534700美元只指RL。图1右是理论FLOPs而非延迟实测，左TAU聚合不替代分项。',
2:'混合每7线性接1softmax；100K约25%FLOPs是作者理论比较，不能推广等比例省时。7.5T继续预训练先于SFT/RL。相关工作列混元T1只是当时披露状态。',
3:'表1输入与输出上限分别列，Claude4输出32K与表2extended thinking64K不一致待保留。CISPO2x基于Qwen2.5-32B消融训练步数；不是M1全系统两倍吞吐。',
4:'CPT2.5T恒8e-5+5T降8e-6、70%STEM/code/book/reasoning；自然QA避合成仅该阶段。32K至1M分四阶段未列全部中间窗；SFT数学编码约60%。',
5:'式1PPOmin与KL、式2组相对优势；正优势高比率反思词被裁是作者初始实验解释。std修正/零方差处理未具体给出，不把所有词元都一定有非零梯度。',
6:'图2Qwen2.5-32B、AIMEavg32、横轴Step，半步数非墙钟。式3sg(r)logp、式4有效token总数分母、式5截权重；16轮offpolicy/生成批，下界设大epsilon取消下截断。',
7:'式6/7可选mask严格>上界、<下界；与PPO讨论应区分梯度等价和前向值。CISPO截断有偏、无KL，动态采样/长度惩罚沿DAPO。训练推理数值差异定位LMhead。',
8:'图3Pearson0.987319到0.997135，不是误差为零证明。AdamW beta2 .95、eps1e-15是本架构经验；连续3000个token各p>.99才提前截断，不是字符串检测。',
9:'数学近50K、逻辑53K/41任务、竞赛编程30K，软件数千；SFT/RL分开和去基准污染。作者pass@10与passrate措辞并存，不能自行推导精确筛选实现。',
10:'SE执行/编译/回归反馈；通用25K分有真值和无真值。GenRM五档、有参考的pairwise -1/0/1、约束规则+模型质量；不是所有任务奖励都可由确定规则核。',
11:'GenRM离线调优仍有在线长度偏好，需监测重校准；参考答案SwissRound选择。先可验证再混一般任务。80K从40K继续，不是同一权重只改max_new_tokens。',
12:'40→48→56→64→72→80K，PPL与长度p99决定阶段；长负样本导致token权重失衡。后期联合sample/token归一化未给公式/系数，降低梯度阈值和IS上界未给具体值。AIME/GPQA32平均，代码16平均非pass@N。',
13:'表2共17任务9模型；80K相对40K的MRCR128K/1M与retail下降，MultiChallenge相同。HLE星号为文本子集，预算不同。SWE Agentless双阶段定位与LongBench503题说明继续下页。',
14:'LongBench长度单位words非tokens；TAU GPT4.1模拟用户/40交互/无自定义工具，MultiChallenge GPT4o裁判。正文大体更强不等于逐任务更强。长度/准确率共变不能独立证明增加长度的因果效应。',
15:'图4三任务双轴/约4500步曲线并非逐点单调；图上AIME2024终点约86而正文举68→80是描述范围，不能把截图数字伪造为原始训练日志。结论后接参考。',
16:'参考页从Titans到How to train HiPPO前，列SSM/线性注意力与R1；仅阅读书目条目，不增加被引用论文全文信用。',
17:'参考页含SynLogic、Agentless前的SWE/竞赛编码/数学与逻辑；这些是后续核数据生成/验证的线索，不因书目出现就扩成已读。',
18:'参考含Dr.GRPO分析/AdamW/MiniMax01、MRCR数据与RWKV两条2024同题；重复书目保留，不把重复条目计两篇原文阅读。',
19:'参考含LightningAttention2、Qwen2.5、PPO与Samba；cosFormer2021/2022不同会议描述需按实际原文另外锁版本，不由本表纠正上游。',
20:'参考含DAPO前的DeepSeekMath/HybridFlow/混元T1与高熵少数token研究；当前只读书目，不读被链接网页。',
21:'参考尾含MMLU-Pro、CoT、SimpleQA、Agentless、TAU、DAPO、NSA与SimpleRL；书目与实验版本不是同一个证据层。',
22:'贡献者按字母顺序列完整姓名；不是另一个方法或实验附录。未从作者名单推断个人职责。'}
visual={1:'图1五组柱形与理论FLOPs横纵轴/图注；没有原始点数据。',3:'表1六模型输入输出数字与脚注。',5:'式1/2全式，修复文本抽取优势符号缺码。',6:'图2轴/三线/2x箭头，式3/4/5停止梯度与总token分母。',7:'式6/7全部mask与严格不等号；上下两种epsilon用途分开。',8:'图3全部坐标/色条/两Pearson数值及对角线，不量化每个散点。',13:'表2全部17行/9模型与HLE星号，未混同不同预算或子集。',15:'图4三任务的双轴趋势与结论/参考起点；未数字化每点。'}
rows=[]
for n,note in notes.items():
 text=C/f'page-{n:02d}.txt';png=C/f'view-{n:02d}.png'
 rows.append({'page':n,'text_path':text.relative_to(R).as_posix(),'text_sha256':hashlib.sha256(text.read_bytes()).hexdigest(),'text_read':'entire_extracted_page','visual_actually_viewed':n in visual,'visual_path':png.relative_to(R).as_posix() if n in visual else None,'visual_sha256':hashlib.sha256(png.read_bytes()).hexdigest() if n in visual else None,'note':note,'visual_scope':visual.get(n),'new_Datawhale_credit':False})
(R/'research/reading/minimax-m1-pages-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
class Links(HTMLParser):
 def __init__(self,s):super().__init__();self.links=[];self.feed(s)
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if t=='a' and any(x in a.get('href','') for x in ['license','creativecommons']):self.links.append(a['href'])
license_links=Links((C/'abstract.html').read_text(encoding='utf8')).links
html=(C/'paper.html').read_text(encoding='utf8');report={'pages_text_read':22,'pages_visual_read':list(visual),'figures':4,'tables':2,'numbered_equations':7,'bibliography_elements':html.count('class="ltx_bibitem"'),'license_links':license_links,'github_commit_date':json.loads((C/'github-head.json').read_bytes())['commit']['committer']['date'],'upstream_report_URL':'https://arxiv.org/abs/2506.13585v1'}
(D/'paper-reading.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False))
