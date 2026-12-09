# Lab29：早期GPT的参数、任务损失与提示预算

本实验连接GPT2018的任务微调、GPT-2的固定语言模型任务接口与GPT-3的few-shot评估。默认只用Python标准库，不加载任何模型权重，不联网，不调用API，不安装TensorFlow。

正式算术与分词运行使用Python3.12.10。默认实验没有第三方依赖；可选分词复测另用`regex==2026.9.10`。读者正文在本站对应的早期GPT专题、三篇带读和实验页。

## 文件和数据从哪里来

| 文件 | 内容 |
|---|---|
| `early_gpt.py` | 原创逐矩阵计数、候选头损失/梯度、6NT、评分规则、缓存mask与预算 |
| `check_examples.py` | 19组针对性边界及数值检查 |
| `verify_results.py` | 不导入主程序的独立复算、输入SHA核对、CLI复跑和拒绝覆盖检查 |
| `tokenizer_probe.py` | 可选；读取用户已有的固定官方小分词器，先核SHA再执行，无下载代码 |
| `data/prompt-fixture.json` | 本书原创提示与官方GPT-2分词器实际输出ID，包含还原文本与来源摘要 |
| `outputs/formal-20260920/report.json` | 本次真正CPU运行的算术结果，不是模型生成或训练轨迹 |
| `SOURCES.md` | 原始版本、精确文件URL、许可使用范围 |

配置常量就在主程序中：GPT2018 V40478/T512/d768/L12、无末LayerNorm；GPT-2 V50257/T1024，4档层数与宽度按固定发布配置。输入/输出词表绑权。2字节权重与2字节KV是明确假设的内存算术，不宣称原始TF脚本用该精度运行。

分类头用人为指定的两个二维隐藏向量、学习率0.1、标签0。额外LM概率0.5与0.25只用于算联合目标；并未构造Transformer来反传这个辅助项。GPT3 6NT只用附录D的舍入参数与300B训练token，未推断未公开投影布局。

## 运行并保留自己的结果

在仓库根目录执行，Windows/macOS/Linux均可；`python`应指向你的Python3环境：

```bash
python -X utf8 labs/29-gpt-early/check_examples.py
python -X utf8 labs/29-gpt-early/early_gpt.py
python -X utf8 labs/29-gpt-early/verify_results.py
```

第一条执行检查，第二条仅打印JSON，第三条检查仓库保存的正式报告。若想保存新报告：

```bash
python -X utf8 labs/29-gpt-early/early_gpt.py --output-dir runs/gpt-early-first
python -X utf8 labs/29-gpt-early/verify_results.py --report runs/gpt-early-first/report.json
```

输出目录必须尚不存在，程序会创建父目录但拒绝复用目标目录。已有正式输出不应被覆盖。不同Python版本可能有极细浮点差异；保存环境信息，先分析差异，不修改历史数字来让检查通过。

## 应当观察到什么

- GPT2018预训练形状合计116,534,784；GPT-2四档为124,439,808、354,823,168、774,030,080、1,557,611,200。计数不含微调新符号/任务头，也未把共享输出表重复算一次。
- 构造分类损失0.3132616875，固定隐藏向量后仅更新头，变成0.2990778383。初始任务项加0.5倍构造LM均值后为0.8331220729。这不是语言模型能力改进结果。
- 两种候选评分方法确实反转排名：平均条件log概率选A，条件减背景log概率选B。
- 当前一个查询加3个旧KV时，mask为`[1,1,1,1]`；query长2/key长4时，两行分别为`[1,1,1,0]`、`[1,1,1,1]`。
- 固定GPT-2分词器测得K=0/1/2/4提示分别66/93/135/218 token。所有题干、答案演示与完整token ID都在fixture，query没有生成答案。
- 最大GPT3档用174.6B参数和300B token计算约3.1428e23 FLOPs、3637.5 PF-days。不是GPU天数、实测功耗或价格。

## 可选：重新编码，而不读取模型权重

默认实验可以完全离线读取测量记录。如果你另有与`SOURCES.md`一致的文件，目录需为：

```text
gpt-2-cache/
  src/encoder.py
  models/124M/encoder.json
  models/124M/vocab.bpe
```

在单独环境准备可选依赖后，给脚本该目录：

```bash
python -m pip install -r labs/29-gpt-early/requirements-tokenizer.txt
python -X utf8 labs/29-gpt-early/tokenizer_probe.py --encoder-root /path/to/gpt-2-cache --output my-tokenizer-measurement.json
```

Windows示例将路径替换为`"C:\资料\gpt-2-cache"`。上面文件不是模型权重：程序只检查分词源码、约1MB词表JSON和约0.46MB合并文件，核SHA后才加载。不会自动取网上最新版，也不会把字面endoftext字符串当专用token。源码导入时禁写bytecode，不修改外部分词缓存。

报告中的Python/regex版本是实际运行环境；若只比较编码结果，应比较cases、vocabulary和source_sha256，不能因为软件版本字段不同就把全部数据视为相同运行。

## 检查覆盖什么

19个测试方法核对五组历史精确计数、末归一化差值、非法维度、交叉熵极值/平移不变性/标签边界、分类头中心差分梯度和真实一步下降、联合目标均值、候选排名、方形/缓存mask与非法长度、提示预算边界、K与query结尾、fixture内容一致性及6NT。

保存报告的验证器另用紧凑公式与Decimal重算参数/FLOPs，用解析概率独立复算损失及更新，核源文件SHA；执行主程序打印模式确认数值一致，尝试已存在目录确认拒绝覆盖且旧文件未变。默认验证器不重新执行官方分词器，完整重新编码是上一节的可选步骤。

这些检查不证明论文所有实证结论、所有任务分数或所有练习答案。页面的练习推理另由作者与编辑人工审读。

## 常见错误

`FileNotFoundError`指向fixture时，确认保留了整个Lab目录。源SHA不符时，用自己的版本重新建立一份测量记录，不沿用当前token数量。mask第一个新查询只能看一列时，检查是否忘了过去缓存的位置偏移。参数多一个大词表矩阵时，检查绑权是否重复计数。不要删已有输出目录来“修好”拒绝覆盖提示，换一个有意义的新运行名。

## 后续小型 ICL 实验的原设计与实测入口

以下保留原先的计划。2026-12-09 已在 CPU 上执行五次 2,000 步训练。参考结果单放在 [mod7](mod7/README.md)，与上面的历史算术报告分开。要先看数字，只需标准库运行 `python -B -X utf8 labs/29-gpt-early/mod7/review.py`。训练脚本另需 PyTorch 和 NumPy。

1. 原创数据：$y=(ax+b)\bmod7$，a取1…6、b取0…6，共42个任务。输入只显示若干x/y演示与query，不把a/b直接给网络。同一提示中演示x不能重复，也不能等于query。
2. 固定seed2020打乱42个任务，30/6/6分给训练/验证/测试；完整划分落盘。测试query遍历0…6，各自使用预先固定的不同支持集。另测“训练任务的新支持集”，与未见任务严格分开。
3. 候选CPU模型：2层、宽64、4头、FFN256、普通dense因果注意力、上下文128、固定小符号表；float32，Adam(.9,.95)、学习率3e-4、batch16、最多2000步，运行5个模型seed。保存配置、数据顺序、损失、检查点和全部评测输出。给真实测时，不预填分钟数。
4. 教学首版可只对query答案位置计算CE；这和GPT3所有token的预训练目标不同，须明确标示。若改为全token损失，作为独立消融并固定有效位置分母。
5. 固定参数与query，比较K=0/1/2/4。同一query使用固定支持序列的不同前缀，推理前后核参数SHA不变。报告每任务accuracy、query NLL、每seed结果和汇总，测试不能用来挑提示。
6. 基线：训练标签频率猜测，以及用两条不同x演示解模7线性方程的算法。模7为素数，两个不同x之差可逆，可由两例确定a/b；一个演示通常不能唯一确定任务，不能期待one-shot理论上必满分。
7. 对照：只改变示例顺序、打乱示例答案、移除演示；不要同时更换模型、数据和损失。必须检查任务集合互斥、答案不泄漏进query输入、标签移位与loss mask分母正确、解析基线还原原映射。

如果模型利用示例，只能说明在该合成分布中有上下文依赖；如果没有学会，需区分优化、模型容量、数据与任务可辨识性。不能拿任一结果替代GPT3的自然语言评测，也不据此断言现代大模型的完整学习机制。
