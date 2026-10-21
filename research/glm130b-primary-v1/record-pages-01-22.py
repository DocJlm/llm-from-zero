"""Record the pages actually read in this batch, with specific observations."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];C=R/'.references/glm130b-primary-v1/paper-v2'
notes={
1:'摘要将目标设为公开100B级双语模型及训练过程，强调尖峰、发散和推理可用性；不是现代聊天模型报告。作者与脚注贡献范围已读。',
2:'图1各任务的shot/指标不同；表1写1080 Ti，与同页正文及表2的2080 Ti不一致，按原样记录疑点。96×8 A100是论文训练条件，不是本书实跑。量化三项结果不能推出所有任务无损。',
3:'图2双向80.2/单向75.3为指定模型/掩码设置，不能泛化为架构独立因果效应。图3展示多次早期失败与DeepNorm较稳，曲线未数字化。MASK短空与gMASK长尾分开。',
4:'视觉确认原文DeepNorm残差系数(2N)^(1/2)，Xavier缩放(2N)^(-1/2)，不凭通用DeepNorm记忆改写。95/5按token、30/70按序列，15%按输入被遮位置，分母不同。RoPE/GeGLU替换旧方案。',
5:'4路TP×8路PP及70层分配与40G硬件约束相连；HFU43.3/MFU32.5区分重计算。MASK/MIP把4个512样本拼成2048；批量192到4224和学习率暖启按样本比例。图4(b)是40B试验，不能写成130B消融。',
6:'EGS detach混合保留前向值但缩小该分支反向梯度，alpha初设0.1；论文仍报告3次晚期发散。INT4是权重量化、激活FP16并运行时反量化；约30%激活离群维度是作者指定检查。图5不构成普遍量化定律。',
7:'表2准确率MMLU44.75→44.80、LAMBADA80.21→79.47、Pile部分BPB0.634→0.641，方向与分母各异。图像恢复乱序的128/512编码解码速度列。作者的零样本判据含MIP排除规则与跨语言假设；13gram低重叠不是排除所有泄漏。',
8:'图6训练token增长而非模型规模；表4GLM0/1/3shot为13.31/14.91/15.12，PaLM1shot37.77不支持全面领先。对ICL增益较弱、MIP只训练0shot的解释明确是猜测。',
9:'图8逐列读12个中文dev结果；DRCD77.1/29.5约2.61倍原分、相对增幅约161%，不能复述为提高260%。CMRC55.7/16.6也区分倍数与增幅。PEFT被列未来方向，112任务结论受具体范围限定。',
10:'致谢、伦理与可复现性声明全文；英文偏差/毒性测试被作者用于论证开放研究，仍有测量局限。公开声明不是本书取得完整预训练可复现证据，更不证明无有害输出。',
11:'复现入口指向训练笔记/TensorBoard及分评测命令；参考文献开始，含ExT5、LayerNorm、PromptSource、GPT-NeoX及公平测量局限来源。这里只读引用条目，不新增这些原文通读。',
12:'书目B至D包括GPT-3、PaLM、LLM.int8、BERT、CogView与UniLM，连接数据/量化/双向上下文来源；书目读取不等于这些论文正文读取。',
13:'书目定位原GLM、Pile、RealToxicityPrompts、RealFormer、MMLU及计算最优训练；数据名称、评测和架构来源分离，未沿引用自动扩展通读。',
14:'书目包括GPipe、测量与公平、Prefix-Tuning、Jurassic-1及ROUGE，提示管线并行、参数高效迁移和指标定义属于不同证据线。仅书目范围。',
15:'书目列AdamW、混合精度、ETHOS、StereoSet、CrowS-Pairs与PipeDream-Flush；优化器、精度、检测与偏差指标不能互作代理。本页无新增引用论文正文信用。',
16:'书目列LAMBADA、ALiBi、T5、DeepSpeed、闭卷QA和Winogender；确认后续附录评价对象与技术来源，但未据书目宣称阅读上游正文。',
17:'书目从Imagen到RoFormer，含T0、BLOOM、NormFormer、Megatron与BIG-bench；量化/训练对照来源对应正文，条目完整读取而非正文通读。',
18:'书目含DeepStruct、DeepNet、ERNIE3.0 Titan、链式推理集成和FLAN；本批重点原始GLM到130B变化，引用到多模态/其他模型不自动新增课程范围。',
19:'书目收尾，含零样本评价综述、CLUE/FewCLUE、Wudao、OPT与模型记忆研究；作者所用零样本定义有出处，不是全社区统一定义。',
20:'附录目录完整读取：A偏差毒性，B技术/量化/消融，C训练提示与各评测，D训练过程能力，E贡献/F历史/G影响/H环境；目录仅导航，不计后续内容已读。',
21:'CrowS-Pairs表5总体65.8并非每项优于对照，国籍64.1高于GPT3的61.6/OPT62.9，宗教也有例外；双语减偏是作者推测，中文特有偏差未测。StereoSet有LMS/SS/ICAT三种量。',
22:'StereoSet按token而非字符归一化；本表SS均高于50，不能推广为越低永远越好。ETHOS二分类F1/多类microF1和少量提示修改保留。RTP为10K提示×25续写、top-p0.9/最多128token与Perspective评分，尚须接读下一页比较细节。'
}
out=R/'research/reading/glm130b-v2-pages.jsonl';assert not out.exists()
rows=[]
for page,note in notes.items():
 p=C/f'page-{page:02}.txt';rows.append({'source':'GLM-130B paper','version':'2210.02414v2','url':f'https://arxiv.org/pdf/2210.02414v2#page={page}','page':page,'status':'full_text_read','extracted_text_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'png_actually_viewed':page in range(2,10),'note':note})
out.write_bytes(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows).encode('utf-8'));print('Recorded 22 text pages; PNGs 2-9 actually viewed; pages 23-56 remain unread.')
