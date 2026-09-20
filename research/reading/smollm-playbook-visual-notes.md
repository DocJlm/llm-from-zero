# Smol Training Playbook 图表核查

2026-09-19。MDX 固定 Space SHA `179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9` 的正文已经逐段读完。21 张导入静态图全部实际查看。浏览器打开官方 Space，并从其 PDF 链接下载 209 页官方导出，SHA256 `ffc3c31fdc1c4dd20836dd6909a71656cecd74a567ba2a008f33bbad9066550c`。该 PDF 是获取时在线导出，不冒称与上述 Git 提交完全相同。

PDF URL： https://huggingfacetb-smol-training-playbook.hf.space/the-smol-training-playbook-the-secrets-to-building-world-class-llms.pdf

图片提取索引 `.references/smollm-primary/playbook-pdf-figures.json` 的 viewed 状态仅标记实际看过的图片。页码为 PDF 从 1 开始。另实际查看整页 24、25、28、29、31、32。MDX 全文阅读不等于读完该 PDF 的额外 bibliography 或运行全部交互状态。

## 静态图核对

- 第 10–20 号（0 起算）导入图补读：HF 参数筛选 UI、None 系统指令、midtrain 重启损失、DDP/ZeRO3 差异、Thinking Machines 表、Nsight、内存金字塔、roofline、NUMA 拓扑、NCCL、温度图。
- 内存金字塔写的是 132 个 SM 合计的寄存器/L1 带宽，正文把总量写成 per SM，不能照搬。
- roofline 点远低于两条屋顶，单凭位于转折点哪一侧不能确定实际瓶颈。
- NCCL 图标明 Allreduce Bus Bandwidth，不能当某根物理链路单向带宽。
- 6602×3376 NUMA 图检查了全局拓扑（双 NUMA、各四 GPU）；细小缓存标签不声称全部逐字检查。
- 温度图能看到 85°C 异常卡及 throttling，不代表所有非零 clocks reason 都是热降频。

## PDF 1–129 页实际图像观察

- p1 装饰曲线，p3 决策罗盘，p4 热图只导出局部；p5 目标反例、p6 决策树。
- p16 参数计算器默认 16 层/2048宽/MHA，1.34B；p18 benchmark viewer 只显示四行例题，非数据集全读。
- p23 MHA/MQA/GQA/MLA 图中缓存范围；MLA 简图未展开所有位置编码细节。p24–25 消融 GQA 大比率/MQA 略差，层数也调整，不能讲成只改 KV 的严格同架构实验。
- p26 文档长度分布按文档数而非 token 数。p27 文档级 causal mask 方块；p28–29 loss 很近、不同任务变化不齐。
- p30 tied embedding 省一份 V×d；p31 计算器的 Llama 1B 8KV 与实验基线 4KV 需区分；p32–33 tied16/untied12/untied16 比较预算与架构同时变化。
- p36 RoPE 第一维频率1对应57°，图解相对角度只是简化；p39–40 NoPE 消融接近，不自动推出所有规模结论；p42 只看到窗口8的默认状态。
- p44–47 z-loss/no-decay 的 loss 与部分任务差异小，Winogrande 波动明显，避免过读。
- p50 MoE efficiency leverage 是同 loss 计算量比。p60 lightning 图中 hybrid 的 NIAH 明显高于纯 linear，不能把收益直接归因纯 linear。p63 架构选型树。p65 阿拉伯语 token 数大幅不同，但压缩率不等于任务能力。
- p68 fertility、continued words 两表：中文分词口径需要定义，不能跨语言把 word 当同一个天然单位。
- p74–75 学习率示意纵轴导出全部变成0，不能从图读精确 LR；配方以 YAML 为准。
- p76 WSD20% 最终 loss 略低、WSD10%接近，途中loss并不一贯更低；六任务差异有噪声。
- p78 LR 0.05 训练失败，0.005早期 loss 下降快但下游弱于0.0005，说明只看训练loss不足。
- p87 退火消融从共同主干分支，与从零100B训练不能混成同种证据。
- p91–93 吞吐周期下降及修复，修复后仍有部分下降；不能声称完全恒定。p96 TP2 bug修复后loss靠近TP1，p97六任务均改善但曲线不是精确可重复值。
- p98 官方导出嵌入空间显示 error，内容不可读；保持缺口。
- p100 SmolLM3 web/code/math 三阶段示意在8T、10T切换，精确YAML步数换算略不同。
- p102 图纵轴标win rate (%)但数值约2–5，未给聚合算法，正文不引用这个总分。
- p103 后训练路线图说明SFT并非所有方法的数学必要前置，不代表无SFT总是有效。
- p108 AIME示例只五行、文本省略；p115 chat template显示的是26行局部视窗，完整模板另读文件。
- p116 hybrid在no_think的GlobalMMLU下降；p117系统指令漏入数据的团队记录。
- p119 多轮指令遵循初始第3轮约6%，p121加入IFThink后约91%，与单轮平均分不是同指标。
- p122 user label遮蔽但input保留。p123 masking主要提升IFeval，其他不一致。p124 packing减少padding但需避免跨样本语义串扰。
- p125 packing加速伴随每batch有效token大增；p126同batch时部分评测下降，p127降batch可恢复；不能把packing本身当无条件质量损失。
- p128 LR曲线两模式最优不完全同一点；p129 epoch3后非思考模式收益趋缓，不是训练越久必然越好。

## PDF 130–197 页实际图像观察

- p130 CWM 的预训练/中期/SFT/RL 流程是外部例子，不是 SmolLM3 的训练流程。p131 中期重启 loss 变化，以及 DDP/ZeRO3 对照，说明框架差异要先排查。
- p132 Llama-Nemotron 与 OpenThoughts3 混合在三个任务更好，IFEval 则并非同样；p133 中期训练提高推理、代码与知识指标，IFEval 接近持平。
- p135 Orca/p136 Snorkel 只显示少量截断数据行，不计为数据集全文读。p138 APO 在所显示 no_think/IFEval 模式领先；p139 学习率在两模式间有取舍，p140 beta 变化并非单调，p141 增加偏好数据在某模式可能有害。
- p142 聚合图仍用约2–5的“win rate (%)”坐标且算法未说明，不照搬。p144 no_think 长度均值2097/中位723，但可见分布主要短于1200、右端4000；可能有图外长尾，不能仅由可见柱图核定均值。think 约16733/16769，分布到32768。
- p145 为发布后独立 RL：奖励从约0.3至0.8，长度由约1k至7k。p147 长度惩罚降低奖励；p148 图例长度区间比147整体偏移500，精确比较需额外查数据。p149 默认短长度分布；p150 AIME 的 SFT4/APO8.5/GRPO20 对应 no_think，不能混用 think 的36.7。
- p151 外部 Qwen3 on-policy distillation 表揭示知识保持与任务收益的取舍；p152 描述训练器与生成器权重同步，不是 SmolLM3 运行记录。
- p154 SM 为示意结构。p159 存储层级带宽须区分全GPU与单SM。p161 显存局部复制峰值近2TB/s，不能直接代替训练吞吐。p162 roofline 的内存利用仅0.39%、计算0.02%、运行2.59µs，不能称带宽已饱和。
- p164/167/171/173/174/180/190 展示通信路径；Gen4 x8约16GB/s、Gen5 x16约64GB/s、NVLink900GB/s双向合计的口径不同。p165 NUMA检查整体拓扑，小字未逐字读。p168 主机设备复制14.2GB/s与Gen4 x8条件一致。
- p169 延迟纵轴为µs、值约1400，但图注说1.4微秒，存在约1000倍单位冲突；不用于正文定量。p175 点对点360/40/3GB/s为特定两卡NVLink/EFA/CPU路径。p176 AllReduce约480与p178 AllToAll约345是collective指标，不是同一物理带宽。
- p177 明确标bus bandwidth；p181 多节点AllToAll约50对单节点345、AllReduce约300–350对480；p182延迟轴同时出现µs/ms，读值必须看单位。
- p188 四组存储表已查看：CPU路径scratch峰值26.6GiB/s、FSx约4.2、root/admin约1.1，所示GDS不支持，不能转写为GPU直读实测。
- p192 一卡85°C；p193 扩至14节点后坏卡使带宽约100对正常350，体现最慢工作者影响。p196 Amdahl固定串行比例下吞吐饱和、效率下降，不能讲成吞吐必然下降。
- p197 内存图74073MiB≈72.34GiB≈77.67GB，图注74GB混了单位。组成包括BF16权重5865MiB、FP32主权重11730、梯度11730、Adam23460、激活21288、开销104；峰值在后续迭代，不是初次加载。
- 补查p27图1为外部IntraDoc上下文困惑度实验；p48 LingMoE实测约1e18–1e20 FLOPs、虚线外推到1e24；p49 DeepSeek架构图不是SmolLM；p52固定8活跃+1共享专家但改变总专家，计算预算未覆盖权重内存；p53低激活率拟合；p57全局batch均衡表显示PPL/任务改善但属于外部MoE工作。相关论文不因图已看而标全文已读。

## 完成范围与剩余边界

已实际查看113个PDF提取图像（其中第24、25、28、29、31、32页通过完整渲染页查看），加21张MDX静态导入图。PDF209页导出版本用于检查图像；正文以已完整读过的5807行MDX为准，不重复计全文。PDF201–209页附加bibliography未逐条阅读全文。交互控件只核默认导出状态，其它筛选/模式未操作；p98嵌入空间导出报错；少数表格是局部可视窗口。外部论文与数据集只按独立实际阅读登记。
