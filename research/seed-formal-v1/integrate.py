from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sources=[{'title':'Seed1.5-Thinking technical report','url':'https://arxiv.org/abs/2504.13914v3','version':'固定v3；主模型、150B消融、评测口径分开'},
 {'title':'Seed-Thinking-v1.5官方仓库','url':'https://github.com/ByteDance-Seed/Seed-Thinking-v1.5/tree/7faa16ca6a169b8a1e221e7fb5b0f5e1705415f0','version':'固定提交；旧命名与报告版本映射'},
 {'title':'VAPO','url':'https://arxiv.org/abs/2504.05118v3','version':'固定v3；价值预训练、解耦GAE、长度参数与消融边界'},
 {'title':'DAPO官方项目','url':'https://github.com/BytedTsinghua-SIA/DAPO/tree/33fe3176f0bb212588e84fc8ccf50dd554975144','version':'固定项目与既有NeurIPS2025论文/历史verl采用记录'}]
prereq=[{'id':'course-baselines-values-advantages','title':'基线、价值与优势','link':'/zh-cn/course/11-reinforcement/baselines-values-advantages'},
 {'id':'course-mixture-of-experts','title':'MoE的路由与参数账','link':'/zh-cn/course/09-modern-architectures/mixture-of-experts'}]
shared=['course-baselines-values-advantages','course-controlling-policy-changes','course-small-reward-training','course-rl-resource-costs','course-mixture-of-experts']
def write(slug,meta,body):
    p=R/'docs/zh-cn'/(slug+'.md');assert not p.exists()
    p.write_text('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+body.strip()+'\n',encoding='utf8',newline='\n')
def body(file):
    t=(R/'research/seed-intake-v1/candidates'/file).read_text(encoding='utf8')
    return re.sub(r'^---\n[\s\S]*?\n---\n','',t,count=1).strip()
m=body('model-seed-thinking.md')
m=m.replace('本页聚焦这条早期推理路线。Seed-OSS、后续Seed1.6/1.8/2.x及视觉、生成和声音分支另行研究，不能从这一份报告推断整个Seed家族的当前结构。',
 '本页聚焦2025年4月的早期推理路线。Seed-OSS、后续Seed1.6/1.8/2.x与视觉、生成、声音分支属于不同版本线，不能从这一份报告推断整个家族的结构，也不能拿后代公开配置补前代未知。')
m=m.replace('## 2. 每个词用20B，为什么不能只存20B','## 2. 一次只激活20B，为什么不能只存20B')
m=m.replace('设计实验时应同时保留训练用奖励与独立验收。例如训练器只接受有理数表达式，独立评分器另核分子分母、除零、未知符号和输出是否完整；错误奖励与真实正确率分开记录。不能只画奖励上涨，就宣布推理能力提高。',
 '设计实验时应同时保留训练奖励与独立验收。下面的原创仓库任务要求先拿两件货再到终点；故意漏检的奖励只看最后地点。错误奖励和完整成功率必须分开。\n\n<WarehouseRouteLab />\n\n配套小Transformer诊断三组都只有0/16完整成功，不能据此说已经学会规划。后来64条真实分组采样中，完整评分全错，漏检奖励却给9条正奖励：这证明反馈有漏洞，不证明短训练已学会主动利用漏洞。')
m=m.replace('这能减少等待，却引入新的问题：','这种设计希望减少等待，也引入新的问题：')
m=m.replace('报告给出系统加速描述，但没有足够的硬件、负载和完整调度轨迹让读者直接重建该倍率。CPU事件模拟可解释等待和版本变化，GPU实现还需测量通信、内存、吞吐和质量，不能把模拟时间写成实测秒数。',
 '报告给出系统加速描述，但没有足够的硬件、负载和完整调度轨迹让读者直接重建该倍率。CPU事件模拟可解释等待和版本变化，GPU实现还需测量通信、内存、吞吐和质量，不能把模拟时间写成实测秒数。\n\n<SeedQueueLab />')
m=m.replace('配套[原创实验设计](../experiment-design.md)将奖励正确性、优势、采样开销和独立成绩分开，采用前还须核相关算法的一手定义与实现。',
 '配套[仓库路线实验](/zh-cn/labs/warehouse-route)已把奖励、优势、采样成本和独立成绩分开：包含可运行数据/评分、SFT/PPO、断点恢复、真实版本队列及CPU至多GPU实验设计。完整训练与短诊断的范围分别记录。')
m=m.replace('[报告带读](paper-seed-thinking.md)','[报告带读](/zh-cn/papers/seed-thinking)')
write('models/seed-thinking',{'id':'model-seed-thinking','title':'Seed1.5-Thinking：长推理先要有可信的反馈',
 'description':'从200B/20B的参数账、难例验证器到优势传递与生成队列，分开理解作者报告和原创实验。','kind':'model','part':'Seed与推理训练','order':154,
 'family':'Seed','versions':['Seed1.5-Thinking / Seed-Thinking-v1.5'],'sourceChecked':'2026-10-26','prerequisites':prereq,
 'related':['paper-seed-thinking','lab-warehouse-route',*shared],'sources':sources},m)
p=body('paper-seed-thinking.md')
p=p.replace('价值预训练则先固定策略，用其回报训练价值模型；换成一份任意价值预测器，并不能保证与当前策略一致。完整的VAPO推导与消融应回到相应一手论文，不把本报告的要点清单冒充完整算法。',
 '价值预训练先固定策略，用其采样回报训练critic。解耦GAE把critic和policy的系数分开：在有限、已终止的回合中，critic取λ＝1、γ＝1，回报目标不再随长度指数衰减；策略可用另一个λ控制估计。换成任意价值预测器，并不能保证它估计的是当前策略的未来回报。\n\n[VAPO v3](https://arxiv.org/abs/2504.05118v3)给出50步value warmup、长度α＝0.05、裁剪low＝0.2/high＝0.28、正例NLL权重0.1，以及512题各16次采样。它们来自VAPO实验，不自动构成Seed主模型的完整配置。α＝0.05在长度10时会给λ＝−1；原采用段未解释这个短序列边界，本书用α＝1做独立教学消融。\n\n<SeedAdvantageLab />')
p=p.replace('完整调度对照应在同一组注册提示上统计已完成、迟到和丢弃数量，既报墙钟时间，也报全部生成token及独立正确率。CPU事件模拟只能给虚拟事件时间；单/多GPU扩展再测真实资源，默认不购买云算力。',
 '完整调度对照应在同一组注册提示上统计已完成、迟到和丢弃数量，既报墙钟时间，也报全部生成token及独立正确率。CPU事件模拟只能给虚拟事件时间；单/多GPU扩展再测真实资源。\n\n<SeedQueueLab />\n\n原创队列用真实PPO版本0/2/4顺序回放，56个token里48个留下、8个旧前缀重采，严格成功0/8；实际工作进程终止后恢复与连续运行相等。这是状态和成本证据，不是SRS全系统复现或推理能力收益。')
p=p.replace('[早期模型专题](model-seed-thinking.md)','[早期模型专题](/zh-cn/models/seed-thinking)').replace('[原创实验设计](../experiment-design.md)','[原创实验](/zh-cn/labs/warehouse-route)')
p=p.replace('本文采用固定v3的全部19页文字和图表定位，相关VAPO/DAPO/HybridFlow引用不自动获得全文阅读信用。','本文按固定v3保留实验分母、公开配置与未知项；相关系统名称不代表完整实现细节已经公开。')
write('papers/seed-thinking',{'id':'paper-seed-thinking','title':'Seed1.5-Thinking带读：把奖励、优势和采样成本逐项对上',
 'description':'逐项解释验证器难例、长序列GAE、非对称裁剪、token分母和带版本生成，核清报告的适用范围。',
 'kind':'paper','part':'Seed与推理训练','order':170,'sourceChecked':'2026-10-26',
 'originalTitle':'Seed1.5-Thinking: Advancing Superb Reasoning Models with Reinforcement Learning','originalUrl':'https://arxiv.org/abs/2504.13914v3',
 'prerequisites':[{'id':'model-seed-thinking','title':'Seed1.5-Thinking模型专题','link':'/zh-cn/models/seed-thinking'}],
 'related':['model-seed-thinking','lab-warehouse-route',*shared],'sources':sources},p)
write('labs/warehouse-route',{'id':'lab-warehouse-route','title':'仓库路线实验：奖励给了1分，货却没有拿齐',
 'description':'原创有限规划任务：独立评分、SFT/PPO、真实采样与恢复、版本队列、过滤成本和CPU至多GPU设计。',
 'kind':'lab','part':'Seed与推理训练','order':171,'sourceChecked':'2026-10-26','code':'labs/157-warehouse-route/README.md',
 'hardware':'CPU数据/诊断训练/恢复与队列已检查；完整CPU三seed和单/多GPU为实验设计',
 'prerequisites':[{'id':'model-seed-thinking','title':'Seed1.5-Thinking模型专题','link':'/zh-cn/models/seed-thinking'},
 {'id':'course-small-reward-training','title':'小模型按奖励更新','link':'/zh-cn/course/11-reinforcement/small-reward-training'}],
 'related':['model-seed-thinking','paper-seed-thinking',*shared],'sources':sources},(D/'lab-body.md').read_text(encoding='utf8'))
theme=R/'docs/.vitepress/theme/index.js';old=theme.read_bytes();assert old==(D/'before/docs/.vitepress/theme/index.js').read_bytes()
text=old.decode('utf8');marker="    app.component('OneParameterLab', OneParameterLab)";assert text.count(marker)==1
nl='\r\n' if '\r\n' in text else '\n'
addition=nl.join(f"    app.component('{name}', defineAsyncComponent(() => import('./components/{name}.vue')))" for name in ['WarehouseRouteLab','SeedAdvantageLab','SeedQueueLab'])+nl
theme.write_bytes(text.replace(marker,addition+marker).encode('utf8'))
print('3 formal pages and 3 async components integrated')
