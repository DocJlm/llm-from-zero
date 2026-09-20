"""Record ranges actually read; this script does not confer reading status."""
from pathlib import Path
import hashlib,json
from bs4 import BeautifulSoup
R=Path(__file__).resolve().parents[1]
C='1e53aa3d1cdd6389b3290c2574641eccc0503242'
base=R/'.references/onpolicy-engineering/cookbook-source'/C
read={
'tinker_cookbook/recipes/distillation/README.md':([[1,163]],'全文：新模型命令与旧结果身份分开；六检查点只读表未访问。'),
'tinker_cookbook/recipes/distillation/off_policy_reasoning.py':([[1,203]],'全文：OpenThoughts3 stream，assistant-only，max_prompts=batch×steps，无test/evaluator；调用supervised.train。'),
'tinker_cookbook/recipes/distillation/on_policy_distillation.py':([[1,186]],'全文：两dataset选择、单教师、LoRA128、默认groups1024；temperature声明未传Config。'),
'tinker_cookbook/recipes/distillation/on_policy_multi_teacher.py':([[1,197]],'全文：每个dataset配单教师再拼接；temperature也未传Config。'),
'tinker_cookbook/distillation/train_on_policy.py':([[1,513]],'全文：教师逐采样token评分，gamma0默认，IS更新、同步采样、fresh/load/resume区别；gamma>0未再mask。'),
'tinker_cookbook/distillation/train_off_policy.py':([],'仅获取和AST定义索引，未阅读正文；不是本轮off_policy_reasoning实际调用的训练器。'),
'tinker_cookbook/distillation/datasets.py':([[1,276]],'全文：零环境奖励、prompt取前1024token、Tulu第一user、Composite长度取min。'),
'tinker_cookbook/rl/data_processing.py':([[1,262]],'全文：组内中心化、轨迹mask、shift、前缀改变拆datum。'),
'tinker_cookbook/rl/train.py':([[270,367],[1304,1338]],'精确片段：_remove_mask、train_step与sampler保存；未审async/stream等其余框架。'),
'tinker_cookbook/completers.py':([[1,220]],'全文：采样参数、logprobs、停止原因、context剩余长度；不等于模型服务实现。'),
'tinker_cookbook/recipes/distillation/harbor_multiturn.py':([[1,35]],'全文：zero_reward及dataset包装；不含Harbor后端全文。'),
'tinker_cookbook/recipes/distillation/on_policy_distillation_harbor_multi_turn.py':([[1,192]],'全文：多轮CLI、任务/预算、temperature正确传入；未运行沙盒。'),
'tinker_cookbook/rl/metrics.py':([[192,211]],'仅discounted_future_sum_vectorized完整函数：整个datum按位置向后累计。'),
'tinker_cookbook/supervised/common.py':([[190,358]],'两个完整函数：next-token shift与datum weights构造/右截断/归一化；其余NLL/BPB函数未读。'),
}
code=[]
for name,(ranges,obs) in read.items():
    p=base/name;b=p.read_bytes();n=len(b.decode().splitlines())
    assert all(1<=a<=z<=n for a,z in ranges)
    code.append({'path':p.relative_to(R).as_posix(),'repo_path':name,'sha256':hashlib.sha256(b).hexdigest(),'file_lines':n,'read_ranges_inclusive':ranges,'lines_read':sum(z-a+1 for a,z in ranges),'status':'full' if ranges==[[1,n]] else ('partial' if ranges else 'acquired_not_read'),'observation':obs})
side_obs=[
'Alpaca引用入口；旁注年份未独立复核，不据此写发展年份。','OpenThoughts数据配方引用，不等于本轮通读其论文。','临床信息抽取蒸馏例子，仅引用入口。','高质量对话数据引用，仅入口。','模仿专有模型的局限引用，仅入口。','DAgger类分布漂移背景引用。','过程监督可更密，不能把所有RL都叫稀疏。','GKD原论文入口，继承旧包，不重复算全文。','MiniLLM入口，本轮未通读。','Qwen3报告入口；表21仅核博客转引。','loss选择对比指回GKD，不据旁注替代原论文。','正future折扣无经验收益所以取0；不是数学等价声明。','mode-seeking博文入口，不新增通读状态。','scheduled sampling背景入口。','高熵token研究入口，不代表逐词反馈全都同等重要。','替换KL regularizer为teacher的工程联系。','本博客全部实验不采用top-k logit蒸馏。','支持集语言是近似实践解释，有限softmax严格支持需谨慎。','June2026更新模型，不能把旧图视为新模型复现。','LoRA原论文入口，本文有r32/r128/full对照。','其他R1蒸馏分数只属作者对照引用，本轮未核报告。','实际reasoning teacher8B、计算比较按32B。','150步约77K prompt，4 rollout/prompt，不是77K回答。','9倍口径：离线教师数据成本不计，OPD教师评分仍计。','30倍口径：离线教师生成也计；颜色分式需结合正文理解。','知识微调与幻觉来源入口。','IF-eval测指令遵循，不代表所有聊天能力。','RL子网研究引用，不能泛化成只动极少参数的定理。','中间训练混合分布研究入口。','Tulu3背景数据入口，原文重新采样答案。','on-policy数据与遗忘引用入口。','纯chat SFT也会退化这一实验观察。','原始文档训练能影响QA上下文，作者对局部修改直觉的反例。','LoRA learns less/forgets less引用，本文仍观察遗忘。','分阶段恢复行为联系PPG，未读该论文。','用LM作反馈联系DPO，不混为同一损失。','inverse RL联系是解释框架。','DeepSeek specialist distillation关联，仅引用入口。','小batch有效依赖学生已覆盖教师可达策略，非无条件。','单题RL也有正面结果，不能断言RL不能重复prompt。','唯一数学prompt极限原文已读；20×256训练设置。','Bitter Lesson引语，非实验结论。','lottery ticket类比不能证明不同网络无法蒸馏。','搜索策略与搜索答案不同的作者解释。','RL遗忘研究入口。','最初自采样需truly on-policy；后续静态数据会离线化。'
]
soup=BeautifulSoup((R/'.references/onpolicy-engineering/blog-2026-09-20.html').read_text(encoding='utf-8'),'html.parser')
side=soup.select('.sidenote');assert len(side)==len(side_obs)==46
sidenotes=[]
for i,(node,obs) in enumerate(zip(side,side_obs),1):
    sidenotes.append({'sidenote_dom_index':i,'content_sha256':hashlib.sha256(node.get_text(' ',strip=True).encode()).hexdigest(),'links':[a.get('href') for a in node.find_all('a')],'observation':obs,'status':'read_in_full_as_part_of_blog; linked_documents_not_implicitly_read'})
web=[]
for name,scope,obs in [
('blog-2026-09-20.html','full article + all 46 sidenotes + 4 tables + 15 images including cover','15-figure evidence in separate ledger; June2026 update included'),
('recipe-2026-09-20.html','full article + commands + 6-row checkpoint table','Current model changes not proof historical checkpoints rerun'),
('losses-2026-09-20.html','full main article, excluding other linked loss pages','advantages are mask; token-sum; next-token alignment'),
('importance-sampling-2026-09-20.html','full main article including math/code and input/output lists','loss negative IS weighted advantages; tokenwise, not trajectory-prefix IS')]:
    p=R/'.references/onpolicy-engineering'/name
    web.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'read_scope':scope,'observation':obs})
out={'date':'2026-09-20','commit':C,'code':code,'code_summary':{'full_files':sum(x['status']=='full' for x in code),'partial_files':sum(x['status']=='partial' for x in code),'acquired_unread_files':sum(x['status']=='acquired_not_read' for x in code),'actual_lines_read':sum(x['lines_read'] for x in code)},'web':web,'blog_sidenotes':sidenotes,'not_run':['Tinker/API','model download','tokenizer download','upstream modules','training','evaluation','sandbox']}
with (R/'research/reading/onpolicy-engineering-reading-ledger.json').open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out['code_summary'],ensure_ascii=False))
