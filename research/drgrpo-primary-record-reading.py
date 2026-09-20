"""Record the root agent's already completed, explicitly bounded reading."""
from hashlib import sha256
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
observations=[
('摘要、Figure1、引言开头','两个归一化被删除；右图reward/length不等于墙钟性能。首页COLM2025与v2日期已核。'),
('Figure2、引言、总览框、§2开头','亲看五项与平均柱；又看170dpi核7B .2和38.2，不能用错误均值扩写精确相对提升。27h/8A100是作者报告。'),
('Figure3、§2.1、三个完整模板','500题下回答倾向、pass@8、反思计数各不同；TXT模板交错靠PNG补齐。'),
('Table1、§2.1续、§2.2–2.3','全读两规模/四种模板表；QA拼接是作者推测；反思迹象在基座出现不能证明RL无用。'),
('§3、公式1–3、§3.1开头','目标β=0、old/current/reference分开；GRPO序列长度与题内std两个分母；verifier不是完美评分。'),
('Figure4、两个bias、Listing1、§3.2开头','先每回答均值与全批token均值作用不同，代码示意不能代替同batch和跨batch期望的区别。'),
('Table2、Figure5全部子图、§3.2续','单步iteration轴；错误回答长度区别，主实验Qwen2.5-1.5B/R1；历史库链接不是当前版本审计。'),
('Figure6全部子图、Table3、§3.3','模板和题集相互作用，四题集57/12/8/2k；没有据最终相近成绩反推各模板权重完全相同。'),
('Figure7、§3.3续、§3.4、结语开头','FineMath/NuminaQA改变RL起点与结果，2epoch/lr1e-5有条件；长度提升与能力提升分开。'),
('结语及参考文献前段','读完引用条目，不记引用论文通读；不采用结语口号为实验结论。'),
('参考文献中段','RLOO、GAE、PPO、DeepSeekMath、Oat与先行博客入口；仅条目阅读。'),
('参考文献末段','Qwen、R1复制等条目阅读，未把这些链接算来源正文。'),
('Appendix A全文公式4–6及推导','baseline对当前动作独立的证明；直接代入含自身均值缺系数，需连下一页说明；局部PPO不是完整新策略期望。'),
('Appendix A末、B、Table4完整、C开头','G/(G−1)与LOO关系；3k/8k不同预算；7B显示值平均不符，保留未知，Oat7B表值一致。'),
('Appendix C、Figure8/9、D开头','3k混合题的两项消融与3独立seed，阴影为标准差，不自动是95%CI或显著性检验。'),
('Appendix D续、Figure10','所有关键词及六模型图例；40000回答分母/对数轴，关键词和裁判都有误判，不是内部机制观测。'),
('Figure11/12、Appendix E/F开头','两个具体假阳性，500题按8回复至少一次；与40000回答频次不同单位。'),
('Figure13/14/15、Table5、Appendix F续','两基座示例；Table5为字符串长度且去截断，不当token；按题挑选后的有/无反思比较不构成因果干预。'),
('Appendix G、Table6、H第一个完整prompt','采样/优化器/clip/KL全配置；8A100约一天，不能无依据补每模型显存；裁判回答格式0/1不评正确性。'),
('Appendix H第二个完整prompt','0/1/2/3分类标准和优先级，反思与答案正确性分别标注；TXT框移位由PNG补齐。')]
def identity(path):
    p=ROOT/path;raw=p.read_bytes()
    return {'path':path,'sha256':sha256(raw).hexdigest(),'bytes':len(raw)}
pages=[]
for i,(scope,observation) in enumerate(observations,1):
    pages.append({'physical_page':i,'reader':'/root','status':'full_text_and_visual_read','scope':scope,'observation':observation,'artifacts':[identity(f'.references/drgrpo-primary/paper/page-{i:03}.{ext}') for ext in ('txt','png')]})
code=[('README.md','full','readme assets images not separately viewed; paper figures separately read'),('train_zero_math.py','full','actor/reward/loss selection/advantage/evaluation/launch all read, not run'),('evaluate_model.py','full','template, n-response averaging, five-task averaging and evaluation verifier'),('pyproject.toml','full','dependencies and package metadata only'),('LICENSE.txt','full','root MIT vs Python file header Apache2 retained'),('oat/utils/ops.py','1–48','masked sum/mean helpers only, rest not counted'),('oat/algorithms/ppo.py','336–574','MC advantages, old logprob reevaluation, masks, scalar loss and optimizer call; strategy internals not read'),('understand_r1_zero/math_grader.py','974–end','grade dispatch, boxed/tag reward entry points; first attempt full tool output truncated so rest not counted')]
record={'date':'2026-09-20','reader':'/root','paper':'https://arxiv.org/abs/2503.20783v2','pdf':identity('.references/drgrpo-primary/paper/source.pdf'),'pages':pages,'additional_visual':identity('.references/drgrpo-primary/paper/detail-02.png'),'code':[dict(identity('.references/drgrpo-primary/code/'+p),scope=scope,observation=note) for p,scope,note in code],'limits':['References, README asset images and links not automatically read.','No upstream import, package installation, model inference or training.','Current pinned code and wheel not proven original experiments.','Only stated code ranges counted despite larger attempted tool output.']}
with (ROOT/'research/reading/drgrpo-primary-reading-ledger.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
print(json.dumps({'pages_read':len(pages),'code_files_full':5,'code_files_partial':3}))
