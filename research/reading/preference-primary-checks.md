# DPO 原始研究包：实际核查与边界

日期 2026-09-20；本记录属于原始资料研究，不是课程或模型训练实验。源码一手阅读与论文全文阅读分别记录，不能用程序通过数替代真实阅读。

## 实际运行

运行环境 Python 3.12.10、标准库 `math/fractions/json`，浮点为 Python binary64。没有 Torch/Transformers 模型执行、采样、权重或数据集下载、API、GPU、依赖安装。

首次运行 `research/preference-primary-arithmetic.py` 全部数值断言通过；输出的描述性检查名误写成“100 coordinates”，实际循环和报告字段一直是 `4×5×4=80`。保留该初始文件为 `research/preference-primary-arithmetic-initial.json`。修正检查名后，以新文件方式产生正式 `research/preference-primary-arithmetic.json`。两份除脚本来源 SHA 和这条描述外完全相同，独立验证器已确认；没有失败结果筛选或调参追求更好数值。

正式报告 SHA256：`6fe70867e68cad03f17ee13398ebac9867b9ed9ba5484fc4e346b25439274ac9`。

### 具体结果

1. 有限三候选 Gibbs 解、提示奖励平移与规范化 Z=1 成立。候选目标差逐项等于 `β KL(candidate||optimum)`；独立验证器另用 Fraction 得到 `Z=2, π*=[1/4,1/4,1/2]`。这验证有限条件下代数恒等式，没有跑任何策略优化。
2. 非零 margin `m=0.9704060527839232`，对 chosen log probability 的正确导数 `−0.19235970227319665`，差分 `−0.19235970227515772`。p17 A.4 末行的系数为 `−0.5076402977268032`；其 Eq.21 按原式字面求导则是 `+0.5076402977199912`，三者不一致。p4/p5/p20 与官方 loss 的定义彼此相容。
3. `m=−1000/1000` 的损失为 1000/约0，导数有限；固定 scores 下 β 趋近零，policy 梯度也趋零。没有把 β=0 代入需要 β>0 的 Gibbs 公式。
4. 构造三候选 `logits=[−θ,−3θ,0]`、均匀 reference、β=1，θ=1，真实算出梯度 `−0.2384058440442351`，学习率0.5，一步 θ→1.1192029220221176。chosen 概率 `0.25949646→0.23986334`，rejected `0.03511903→0.02557623`，DPO loss `0.12692801→0.10131787`。这是共享一个标量的概率模型更新，不是语言模型训练成绩。
5. 可组成有效前缀树的 token 概率、含确定 EOS：chosen policy `.4,.9,1`、reference `.2,.5,1`；rejected policy `.3,1`、reference `.1,1`。序列 sum 的 β=1 margin 为 `+0.18232156`；各回答按长度 mean 后为 `−0.12232820`，偏好方向改变。不是把两个互斥首 token 都赋近1的不合法概率例子。
6. 手工 logits `(4,5,4)`，顺序 chosen0/chosen1/rejected0/rejected1，labels 含 prompt -100、EOS ID0、PAD -100；有效目标数 `[3,3,2,2]`。回答内 sum、两个 pair 外 mean。全80坐标中心差分，作者脚本 h=1e−5、最大误差 `6.395523000080061e−12`；独立验证器改用有界直接 exp 概率和 h=2e−5、最大误差 `5.569850136666332e−12`。首个回答 token 与 EOS 有梯度，忽略 prompt/PAD/最后不预测位置严格为0。reference 作为常量，没有“训练后冻结”的歧义。
7. 4 对拆为 3+1，正确 pair mean loss `0.6823659537305418`、梯度 `−0.14092129172882834`；错误平均两批均值给 loss `0.766788818325153`、梯度 `−0.1293945460594709`。因此不能沿用 token 分母或简单微批均值。
8. 标准库重现整除切分 5 条/2 份会漏最后一条，以及先加 EOS 再截长回答会丢 EOS。只是复现所读代码中的算术规则，没有加载上游数据或声称测出实际数据丢失率。
9. 论文 25k 前缀各4回答共有150k两两比较；人工研究600判断去7个ties成593，与表2数值可对齐。计数只核算原述，不验证人工标签内容。

### 验证器负责什么

`research/preference-primary-verify.py` 校验 69 个来源文件的 bytes/SHA（PDF、入口HTML、27TXT+27PNG、13选定源码/配置）；40条记录的必需字段与唯一path；27全文文字页、22实际看图页、4仅书目页面的标记。

它从 `.references/preference-primary` 作为异工作目录调用本项目算术脚本，完整 JSON 与保存报告相同；再试图写到已有正式报告，得到 FileExistsError，原SHA不变。没有执行原仓库脚本。

这些计数不证明作者真的阅读了全部材料；阅读身份与逐项观察来自人工/代理实际工具阅读记录。69来源SHA也不等于69份独立教程。入口HTML只是快照，未把完整HTML当全文阅读。

## 复验命令

以下命令从仓库根运行。默认复验不写文件：

```powershell
.venv/Scripts/python.exe -X utf8 research/preference-primary-arithmetic.py
.venv/Scripts/python.exe -X utf8 research/preference-primary-verify.py
```

保存自己的研究复验时，用不存在的新文件名；不能对已冻结 JSON 加覆盖选项。脚本所有内部来源以自身位置解析，非根目录调用可用两个 Python/脚本绝对路径。

## 未做范围

未读所选13文件之外的全仓；未核全部 commit 历史；未读取原 datasets 内容/固定revision、模型权重、外部TRL实现；未重新测 gpt-4-0314 或志愿者判断；没有完整读 IPO/conservative DPO 等后续论文；未开展神经网络偏好训练、PPO对比或大规模benchmark。未看PNG的p1和p11–14没有实质图表，其全部文字已读。

研究里保留原文与源码差异，后续正文只解释会影响本章采用结论的项目，不应把初学者文章写成勘误目录。
