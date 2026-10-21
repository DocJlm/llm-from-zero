"""Append actual appendix reading and finish visual-scope records."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];C=R/'.references/glm130b-primary-v1/paper-v2'
notes={
23:'RTP只对第一完整句评分以控制不同分词导致的长度影响，不能称整段毒性已测。图10包含其他模型、预实验与最终训练不同曲线，未抽成原始日志。icetk150000词表含前20000图像ID，GLM此处只用文本部分。',
24:'130000文本token与特殊符号、保留换行的做法已读，不据此假设嵌入矩阵只有130000行。Post/Pre/Sandwich历史叙述受本实验范围约束。旋转内积依赖相对位置，公式不证明任意内容下分数随距离单调衰减。',
25:'GLM130B去掉原GLM第二维，短空沿用第一维，gMASK连续延长；脚注承认后来发现二维RoPE可实现，故不是数学限制。GeGLU三矩阵把内宽改8d/3；24.58→22.31消融是110M+50G材料，不是130B从头对照。气泡公式有理想等耗时假设。',
26:'图11概念排程而非执行trace，底行出现重复B6文字，不照抄作程序。p8/m176得7/183≈3.8%，只占理想调度气泡，不能等同总通信开销或GPU利用率；TP4是作者该平台选择。',
27:'表9速度同时换模型规模与软件实现，8×A10080G/16bit/指定生成长度；不能写成纯架构快8倍。图12为跨序列的离群维分布，4096并行切片说明未与默认TP4强行对应；不是所有激活元素30%异常。',
28:'图13单个hidden state少数大值与图12跨序列并集分母不同。视觉确认absmax文字区间2^b−1与式7的2^(b−1)−1不一致，实际4bit对称范围应据式7/实现核。仅量化线性层，FP16激活与嵌入/LN/bias未量化；小GLM与130B结构不同。',
29:'表10NaN在BLOOM176B的row-wise INT4行，不能当缺失0或挪到col-wise；GLM110M的29.36→3.26说明INT4不是普遍无损。图14为10B英文模型及续训MIP，WiC/ReCoRD会退步，不能归因130B独立贡献比例。',
30:'B9从指定10B对照解释约73%/90%差值，图中已四舍五入，不当所有任务通用比例。八条经验是作者该项目总结；EGS0.1只解决多数数值尖峰，不能保证消除硬件/数据/状态故障。',
31:'图15实际检查28层×4类矩阵的分布形状，橙GLM/蓝BLOOM、纵轴对数且横轴范围各异。只作定性观察，未数字化112面板，也没有覆盖GLM全部70层或证明训练目标单独导致分布。',
32:'关键数据历史：初期误含T0训练与zero-shot-transfer两部分且缺DeepStruct，约23k步才修正；修正不撤销已见。100000/200000/500000为样本截断数，不是token预算。36%是作者估计。手工Jinja提示为研究对象未执行。',
33:'MultiWOZ两模板区分多槽三元组与单槽not given；ACE05事件抽取按trigger及候选role组织，候选顺序shuffle、目标format_triple。阅读模板语义，不把PDF断行当可直接运行Jinja。',
34:'事件识别无答案时不生成；关系任务分联合抽取、条件关系、头实体槽填充与给定实体对分类。样例三元组只是任务格式，未转换成世界事实或本书新训练材料。',
35:'关系模板显式给候选、筛选实体和输出三元组，条件缺失通过模板筛选；KELM扩展schema而非证明抽取泛化。未采用T-REx是作者的噪声选择，不是全面数据质量结论。',
36:'KELM专用模板不枚举全部Wikidata谓词；NER给类型候选、按实体次序输出，Entity Typing可改成指定类别抽取。同一原数据可生成多个任务/提示，不能因此加独立数据份数。',
37:'实体类型提示有列表抽取和单实体分类；TacRED重述成关系分类、槽填充、yes/no。保留头尾方向、候选映射和无答案条件，未把任务重述当新增独立样本。',
38:'TacRED输出关系词或三元组；语义角色数据既问给定谓词的角色，也反向识别谓词。段落说two tasks却列三项，模板名与单角色/全角色操作也需按内容读，不能只按标题归类。',
39:'明确区分作者调用API、自己测BLOOM、引用文献/公开表和未获OPT权重的结果。Pile只用18共有子集，1024上下文+1024计分，按训练集子集比例加权BPB，不是token PPL或简单18项平均；多子集并不领先。',
40:'BIG-bench-lite24任务分候选整段概率与贪心生成，均MASK；MMLU按样本加权而非学科宏平均，预测单字母选项。中文任务用英文提示/标签；EM与accuracy分开。图16补PaLM1shot高值，防止只读0shot优势。',
41:'图像恢复表16：E2E单向GLM三指标都略高于GPT3，和段落所有三数据集都低的概括不符；WikiLingua双向ROUGE高于PaLM但BLEURT低。示例标题E2E却列足球三元组，BLEURT脚注指向ROUGE目录，保留疑点不复制错误命令。',
42:'完整读咖啡店和搬家网站摘要样本；GPT3新增街道细节不在给定属性中，GLM简短输出也有信息遗漏。样本展示不能当事实可靠率，不将例中商业建议当用户指令。',
43:'表17Winogender中PaLM75.0是作者从图估值，必须留星号；Winograd273不领先。表18NQ11.7低于多个对照而StrategyQA60.6高于GPT3但低PaLM；表19分别Acc与EM，基线来源/提示不统一。',
44:'表20清楚提示见过同任务类型；列有CoLA/MRPC，不能仅按段落总称6个NLI。其MRPC未见声明与后表12存在冲突。SuperGLUE声称7/8含MIP、排ReCoRD，与表12再冲突；不得推断真实样本级曝光已清楚。',
45:'图17每点是提示，不是独立训练seed；表21是P-tuning v2结果，与p9把参数高效迁移留未来的正文状态不一致，v2应纳入已列结果。CoT图18各任务有增益，但正文误指图17，后页明确best-of选择条件。',
46:'CoT试两提示×单双向后取最好，不能当预注册单一配置或均值。图19参数轴对数、PPL纵轴倒置，向上代表PPL降低；小大GLM并非只差参数。姓名/翻硬币/列表/日期只是评测任务定义，样例不充当事实证据。',
47:'图20八任务随少数规模点变化，有平台或下降再升；作者将其称涌现，缺乏图中连续尺度/误差区间，不能由折线确认普遍阈值或参数规模唯一因果。只定性看图，未虚构原始点。',
48:'常规提取的键值严重错位，已用上下两张清晰裁切逐行恢复表11：DP24/TP4/PP8/world768，micro1/global4224，hidden12288/FFN32768/heads96/layers70，FP32 softmax/FP16、EGS0.1、lr8e-5/min8e-6、warmup1098632、ramp192/24/5493164。底部有重复配置键且大小写不一，不当唯一完整最终运行配置。',
49:'表12全74行任务/数据条目读过；同一数据出现在NER/关系抽取多行，不能说74互不相同原始数据源。MRPC与ReCoRD明确出现，与p44说明矛盾，保留文献内不一致；没有逐数据下载或审计样本。',
50:'表14为normalized preferred metric，含负值且PaLM3shot无列。GLM code_line_description3shot−8.64等反例否定示例越多每题必升；不同任务不能当同一种原始准确率，比较需保留任务/shot与归一化基准。',
51:'表15读57学科两模型数值：代数/计量经济相同，大学数学、高中物理、moral_scenarios等GLM低于BLOOM；不以总分宣称逐学科领先。缺每学科样本数，不能由四舍五入行数简单平均重建作者按样本总分。',
52:'贡献列表完整读：准备、监控、评测、量化、低资源、文稿与赞助分工。此处Post Training章节是项目后续工作归类，不等于现代SFT/RLHF训练已发生；预训练7月3结束不等于所有评测同时完成。',
53:'项目从2021年12月到2022年正式训练；分清此前1.75T稀疏MoE与130B稠密目标。硬件/通信/优化器恢复/算子精度/数据加载等故障都属于工程证据，不能压成只靠一种数学技巧。旧博客来源不算博客本身通读。',
54:'图21全文实看：恢复需数据状态seed，流水线阶段seed不一致会标签错配；FP32 softmax与EGS组合而非单改DeepNorm。MIP错误时间写20k，与C1约23k不同粒度；清理后不会遗忘。调优平台与历史失败不当通用安装配方。',
55:'开放研究与小企业用途为作者愿景，不能覆盖MODEL_LICENSE实际限制；25%显存宣传受只量化部分权重/运行缓存与加载过程限制。社会风险讨论延续p10，不据开放权重推导自动安全。',
56:'环境数字是作者报告的442.4MWh与0.5810kg/kWh，乘积约257吨；没有本书电表或费用实测。相对GPT3差异同时有电网/硬件/口径影响，不能归因单一并行优化；末段开放研究主张不是实证安全结论。'
}
out=R/'research/reading/glm130b-v2-pages.jsonl';rows=[json.loads(x) for x in out.read_text(encoding='utf-8').splitlines()];assert len(rows)==22
viewed=set(range(2,10))|{21,22,23,24,25,26,27,28,29,31,39,40,41,43,44,45,46,47,48,49,50,51,54}
for page,note in notes.items():
 p=C/f'page-{page:02}.txt';rows.append({'source':'GLM-130B paper','version':'2210.02414v2','url':f'https://arxiv.org/pdf/2210.02414v2#page={page}','page':page,'status':'full_text_read','extracted_text_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'png_actually_viewed':page in viewed,'note':note})
for row in rows:
 row['png_actually_viewed']=row['page'] in viewed
 if row['page'] in viewed:row['viewed_images']=[f'.references/glm130b-primary-v1/paper-v2/view-{row["page"]:02}.png'] if row['page']!=48 else [f'.references/glm130b-primary-v1/paper-v2/view-48-{part}.png' for part in ['top','bottom']]
out.write_bytes(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows).encode('utf-8'))
assert len(rows)==56 and len(viewed)==31
print('Recorded all 56 text pages; 31 distinct pages visually inspected via 30 full renders and 2 table crops.')
