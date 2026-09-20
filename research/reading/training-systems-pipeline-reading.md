# 1213流水线并行：实际阅读台账

2026-09-21。进行中。root负责本轮原始资料阅读，服务同步fill-drain/1F1B、异步权重版本的区别。TS-G最多两调度×两种假设阶段耗时，尚未设计最终fixture、未执行调度模拟，更没有模型、通信或GPU测试。

## 排重和来源选择

完整读training-systems-course-planning.md；另读curriculum-training-systems的1211–1215与TS-A至H范围。宽搜JSONL首次输出截断仅作定位，后续有界提取language-batch11j、14a、23b-mirrors、29b匹配记录的path/status/read_scope及PP相关knowledge/caveats：这些Datawhale记录已有教学内容阅读，明确没有把外链GPipe/PipeDream/Megatron原论文算已读。没有检出三篇原文的完整台账或同名缓存。Llama参考文献条目/其他流程图不算这三篇论文阅读，不扩去读那些无关原文。

官方arXiv入口核GPipe1811.06965v5（2019-07-25）、PipeDream1806.03377v1（2018-06-08）、后续Megatron2104.04473v5（2021-08-23）。三个PDF已下载、按页提取文本并110dpi渲染；身份见acquisition.json。下载/提取/渲染本身不计已读。pypdf提示旋转文字缺失，Poppler提示Symbol/ArialUnicode字体回退，采用图表需逐页视觉核查。

root先探测项目venv，pypdf不存在；改用现有bundled Python/pypdf与Poppler，没有安装新包。已读PDF技能，仅研究读取，不运行PDF创建/编辑标记。所有缓存放.references，不提交。

## GPipe arXiv v5：11页全部实际读完

PDF539195B，SHA697f257e85667829053707594800447f3a75482226ddb6eb24374905c5af6d44。实际全文逐页TXT与11张PNG均读完，包括图1–3、表1–5、脚注与参考文献。arXiv网页题名是Efficient Training…，该v5 PDF页内题名却是Easy Scaling with Micro-Batch Pipeline Parallelism；记录版本差别，不改写为同一标题字节。

| 物理页 | 实际观察及采用边界 |
|---|---|
| 1 | 摘要、引入和全部页内文字；容量/质量示例不是本书实测，模型可表达为有序层序列的条件需要保留 |
| 2 | 图1两图/caption、同步mini-batch介绍和实验任务；每个mini-batch末累积更新，不能把microbatch当独立step；图中容量与性能相关不构成单因素因果保证 |
| 3 | 图2三图全部标签与更新时点，接口与算法全文；图中后向microbatch顺序与依赖明确。BN训练用microbatch统计，故单有同步更新不保证任意跨batch算子与未切批相同 |
| 4 | 表1所有列、§2.3和§3全文；重计算边界存储与内部重算项不同，bubble分母M+K-1。M≥4K可忽略是作者实验观察，非数学零空泡。表标NVIDIA GPU而对应正文称TPUv2；Transformer首列282.2M与11.7G也不能简单按caption12B/param重构，保留矛盾、不拿该表替代资源估算 |
| 5 | §3续、表2/3全数值与caption、图像任务全文；表2允许为容量调batch，不能说只改K/M控制变量。P100无NVLink实验通信表现有具体设备条件，不能普遍断言PP永不受通信限制 |
| 6 | 表4全部数据、迁移条件、NMT数据与模型全文/脚注；预训练迁移和from-scratch基线来源有差别。T(24,8192,16)在后一个分区句中变为32heads，不替作者猜配置；不采用矛盾参数复现实验 |
| 7 | 图3全部曲线/legend和ΔBLEU轴、深宽对比、训练稳定性、表5与batch段；深度收益和更大batch收益都是该任务结果，不是PP调度本身导致质量提升 |
| 8 | 大batch段、SPMD/旧PipeDream比较、单层容量限制和脚注全文；他方法评价是作者观点，PipeDream权重陈旧与版本合同须再读其原文，不能靠GPipe转述代写 |
| 9 | BN续、结语和参考1–16全文；一致训练表述仍需限定随机性/跨样本运算/数值条件，不写无条件bitwise等价 |
| 10 | 参考17–37全文；没有把链接论文和Lingvo源码计为已读 |
| 11 | 参考38–49全文；确认PDF到此结束，没有把“补充材料”文字误作该PDF附录已经读完 |

原文多次指向补充材料，arXiv PDF没有附在末尾。已打开官方NeurIPS2019入口、点击Paper/Supplemental：主论文为另一10页版本，工具显示p1至p4的一部分，没有全文读该版本；网页摘要出现TensorPipe名称，不把其当代码/API另一个项目展开。Supplemental链接是ZIP，web工具无法解析，改下载官方ZIP只读目录，实际内容阅读待下条记录。正文技术优先绑定明确已读v5，后续补充注明会议版身份。

## GPipe NeurIPS 2019 补充：6页全部实际读完

官方 Supplemental ZIP 251745B，SHA `0db6b4cdf659596517422ccdb76fdb27b039e1f858618413cfb3c256a0ee9a2c`；唯一条目 `supple.pdf` 259303B，SHA `22f4a08d43521f47c0e73374bc640ccaec4a8f863537ea67e8ed91be3a8ce56e`。全部6页TXT与PNG均实际读完，包含代码、图1–3、表1–2、脚注及参考1–16。这不把会议主论文另一个10页版本补算为已读。

| 物理页 | 实际观察及采用边界 |
|---|---|
| 1 | 图像训练、迁移超参数与表1全部行；迁移搜索使用20%训练留出，再独立五次运行，不能把不同训练协议的数字当纯调度效果。说明梯度范数一致性的测试，需要继续核具体断言 |
| 2 | 图1完整代码逐行读；先导入 `layers` 模块后又赋值 `layers=[]`，随后调用 `layers.Conv2DLayer`；定义 `_verify_consistent_training` 却调用 `_verify_timestep_counts`，不能照抄成可运行示例。核心断言是一个梯度范数与0.269997的差在1e-6内，并非逐坐标梯度或更新相同。未执行该上游代码 |
| 3 | 1/2/4/8分区35epoch与基线五次均值/标准差；在1.6个标准差内不等于严格等价检验。图2数据分布全部坐标、NMT Adafactor及warmup、裁剪、验证集选checkpoint和BLEU条件均读；正文的350M与补充375M基线不能混成唯一配置 |
| 4 | 温度采样按语言数据占比的1/T次方重归一化，T=5；64k SPM与字符覆盖。表2固定优化器的大batch比较、表达能力讨论与脚注完整读，不推广为大batch始终更好或大模型无过拟合 |
| 5 | 深宽比较与图3完整读；图横轴是training steps，纵轴training loss，不能把更少步数写成更短墙钟时间。图后文字引用图3右边低资源语言，与本页训练曲线不对应，保留版本交叉引用问题；参考1–8完整读 |
| 6 | 参考9–16全部读完，确认材料结束；引用的深宽理论和Lingvo源码没有因此算作已通读 |

## 尚待完成

root尚未读Megatron2021 v5十三页正文。PipeDream v1由指定代理单独逐页阅读，完成记录另存 `training-systems-pipeline-pipedream-reading.md`，此处不代写。没有读取Lingvo、Megatron pipeline schedules或原文外链全部代码。当前0模型/数值机制/调度仿真/通信执行。
