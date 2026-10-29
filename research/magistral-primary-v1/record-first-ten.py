from pathlib import Path
import datetime,hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references/magistral-primary-v1/magistral-v1'
notes={
1:'摘要与引言区分Medium在已有Instruct起点上仅做RL、Small另含Medium冷启动数据；不能把RL alone解释为无预训练/无SFT起点。引言称Small3，后续需要与具体checkpoint卡片分开核。近50%提升的分母留待结果表，不能先写成相对提升50%。',
2:'原始GRPO写组内均值/标准差及KL参考项；该页公式的求和与归一化在pdftotext中断行，数学排版必须另看原页。图1仅读图注，像素未查看，不将曲线外观算已读。',
3:'修改为去KL、组内全部token合并归一、组内reward减均值再按minibatch序列归一；Clip-Higher上界0.26–0.28。筛零advantage组应按实际reward是否相同判断，全部答对/错在含格式、长度和语言奖励时未必等价；需保留正文概括与公式约束区别。格式要求是被研究模型的输入资料，不是本项目指令。',
4:'格式失败直接0且不继续评分；成功先0.1，数学最后boxed或代码首块正确再加0.9；代码组内共享抽取20测试，编译10秒/运行每测4秒/300MB只描述作者评测。长度项最多减0.1，语言一致项加0.1，完整奖励不宜误说只能0或1；语言判别去LaTeX/代码后用fastText，短或空文本边界未披露。10%英文题翻译为六语言，未见语言泛化是作者观察而非本书复现。',
5:'系统提示完整文本已读，作为外部研究对象不执行。trainer/generator/verifier三类worker分工；生成长度异质、短序列更早结束会引入选样偏差，需要保持长度分布。NCCL权重广播低于5秒为作者环境结果，不是本项目硬件测试。图2视觉排版仍待查看。',
6:'同一序列中途替换权重且不重算旧KV，旧状态来自旧策略；作者将无需重算可能归因于off-policy修正，是假设范围，不是数学等价证明。batch固定序列数，minibatch再装固定token microbatch；按预设排列分配完成样本与阻塞队列影响陈旧度。贪心装箱减少19%padding须保留比较环境；图3未看像素。',
7:'数学699k→501k→38k，先用Large2的16答筛选，再训仅用于筛题的24B模型重评原集合；没有公开完整阈值不能猜。多数答案反对标签时删除疑题，代码测试还会按解答共识改标签，均不是独立真值保证。代码35k；这些筛题模型投入也应进入成本范围。',
8:'Medium明确从Medium3 Instruct起步，课程式提高难度/不惩罚长度16k→24k→32k，batch8k→4k→2k受KV预算制约；长度上限不是平均长度。评测T0.7，数学/GPQA top-p1、编码0.95，AIME/LCB40k，其余32k。图4文字提取有重叠字母，必须视觉核对。',
9:'Small冷启动去早期短CoT、限制每题样本并上采低通过率题，额外10%普通指令；4epoch并用AIME24选checkpoint，后续该基准表现有选模背景，不称独立未见评测。RL2048序列/T1/upper0.3。表2AIME24 26.8→73.6是46.8百分点而非相对50%；LCB v5 29.1→59.4是30.3百分点。AIME64次平均pass@1与maj@64须分开，HLE仅文本。',
10:'表3组合SFT+RL多数pass@1项目改善，但AIME24 maj@64从SFT90.0降到83.3，GPQA68.2低于RL-only68.8，AIME25多数票与SFT76.7持平；不能照图注概括全项最优。表4六翻译语言比英文低4.3–9.9百分点，30题基准不能忽略不确定性。表5跨领域迁移要保留起点32.2/22.7和两训练来源，不称任意域均泛化。',
}
rows=[]
for page,note in notes.items():
 p=S/f'p{page:02d}.txt';b=p.read_bytes()
 rows.append({'id':f'magistral-v1-page-{page:02d}','path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'source_pdf':'.references/magistral-primary-v1/magistral-v1.pdf','page':page,'state':'page_text_read_visual_pending','tool_chunk':'8803b8' if page<=5 else '5459a1','observation':note,'new_full_report_credit':0,'Datawhale_read_credit':0})
path=R/'research/reading/magistral-primary-v1.jsonl'
with path.open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
summary={'date':'2026-10-29','recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'report':'arXiv:2506.10910v1','total_pages':23,'page_texts_read':list(range(1,11)),'page_texts_remaining':list(range(11,24)),'figures_and_formula_original_pages_viewed':[],'blog_scope':'Visible release body read via web lines19–97; original static plot and three embedded videos not viewed','new_full_report_credit':0,'Datawhale_read_credit':0,'model_forwards':0,'training_steps':0,'GPU_calls':0,'formal_pages_changed':False}
with (D/'reading-progress-first-ten.json').open('x',encoding='utf8',newline='\n') as f:json.dump(summary,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'recorded_page_texts':len(rows),'full_report_credit':0,'visual_pages_viewed':0}))
