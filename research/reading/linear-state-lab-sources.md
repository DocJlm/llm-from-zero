# 909 / Lab50 来源使用与实际阅读范围

日期2026-09-20；作者 `/root/read_foundations`。旧来源快照、root台账和旧Lab未修改。本记录不把协作笔记当本人新读论文全文。

## 协作研究材料：本轮全文读的是这些笔记

`linear-state-design.md`、`linear-state-primary.md`、`linear-state-source-records.jsonl`全部24项、`linear-state-source-arithmetic.json`；`kimi-linear-primary.md`、`kimi-linear-handoff.md`、`kimi-linear-fla-reference.json`全文。`kimi-linear-evidence.py`本轮只读前140行，没有登记整文件重读。此前Kimi完整研究的固定证据保留原阅读身份，不重复增加全文计数。

root已全文阅读17页线性注意力报告及7份选定源码；这里复用其研究作为章节背景，但本人本轮只直接读下面原页和naive源码。不是重新全文读17页，也没有新读DeltaNet/Gated DeltaNet原论文全文。Delta/KDA状态式采用Kimi报告所给推导，并明确来源。

## 本轮直接读原页/原码

- 《Transformers are RNNs》2006.16236v3：物理页3/4/5/11/12/13文字与对应原PNG都实际读/看。3–4核有限特征、ELU+1、S/z和分母；5核算法1仅分子，不能漏分母链式法则；11–12核前向/逆向梯度累加和缓存基线；12的图5各横轴/语音质量区别已查看；13查看表4与表5列，采用表5(b)batch1同GPU cached70.4/linear61.3约1.14845，未采用跨设备的6.6倍率。其余页本轮不另称亲读。
- Kimi报告固定commit `8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3`：本轮看页3/4/25/27原PNG；读页4/25/27提取文字（页3由原图阅读全文）。3核状态重构平方误差/Delta/GDN；4核非标量衰减顺序及UT；25核写入i到r只含i之后的衰减，i=r单位传播；27完整伪代码核log差、beta的行/列作用、q缩放、读出含对角。伪代码里的“strictly lower triangular”注释不能覆盖实际diag=1屏蔽上三角的含对角读出。正文直接定义正确区间，不堆勘误。
- FLA固定 `f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/ops/kda/naive.py`：本轮全文读两个函数。递推先exp(g)衰减、再误差修正；默认q乘K^-0.5；原码统一转float32；块式要求长度整除。没有执行上游代码，没有声称已读生产kernel。本书独立实现float64、同文档分段、padding、尾块三角求解和状态恢复，不能把这些功能归给原文件。

PDF和每个直接核过的txt/png/代码SHA另存 `linear-state-lab-source-records.jsonl`。整个PDF hash用于身份，不把hash成功当全读。

## 实验制作过程与发现

1. 先写 `linear-state-lab-design.md`，根代理全文审阅批准，再写fixture与程序。固定B2/T6/C2/M3、10有效位置、探针分母30、h=1e-6、seed5001预留且正式fixture无随机生成。没有反复挑输入/种子。
2. 首轮差分采用4e-9统一阈值失败，最先遇到ELU查询误差5.935750196917056e-9。对四个条件逐项计算：positive最大1.7764108239948229e-10；ELU键最大1.3745292709588242e-8。原因与fixture恰有raw=0、ELU两侧二阶导不连续一致。只把ELU中心差分容差改成2e-8，保持h、数据和其他代数/正特征阈值。该失败没有被删去或写成初次全过。
3. 作者检查发现“padding任意有限值”不应受到正特征/单位化零向量的约束。实现改为在映射/单位化前将padding q/k替换为不参与计算的安全值，测试负padding、零padding不变；非有限数据仍全局拒绝。正式输出在这个修复之后首次保存。
4. 19检查通过；逐坐标差分468个，全部Q/K/V与KDA门/初态均包含。数学等价的梯度核查不是训练。全部输出Jacobian的禁路径计数与有效非零对照独立保留。
5. 对JSON真实中途保存/恢复，只声明后续数值前向等价；保存没有保留计算图。内存分块另检查全部梯度，避免混淆训练截断反传与推理状态续算。
6. 末检发现通用状态容器为KDA保存了不用的全零z，数学核心虽为6个数，文件却额外保存2个数。v2删除KDA的z字段并让加载器拒绝这种多余字段；按相同fixture重跑正式结果和全部检查，v1原报告与验证记录保留且未覆盖。补充独立Fraction精确三步复算，当前验证器默认v2。输出、探针loss和梯度未因这项存储修正改变。

## 来源到原创内容

三步正向手算、doc/valid输入、三个维度的值、raw向量、beta/logalpha和非零状态、调序反例全部原创固定。PyTorch实现、标准库oracle、差分、恢复接口均另写；未复制第三方源文件到Lab。UT公式来自原文，正文解释严格下三角与含对角线下三角，不声称算法发明。

正式单头状态账64/48字节的dtype为float64，按本fixture C2M3计算；不含模型参数/训练激活/服务元数据。没有CPU到GPU性能外推、完整模型质量、长上下文训练或真实模型权重验证。依赖安装沿用已审2.8 CPU环境的固定方式；本轮没有安装/更改共享依赖。
