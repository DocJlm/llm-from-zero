# Kimi K2 与必要 Muon 原始资料：冻结交接

2026-09-20。本批只完成研究和小型算术证据，未制作正式K2专题，未修改docs或共享构建。K2与Muon资料完整的本批范围已读；这不表示整个Kimi家族资料已完成。

## 原文范围

- K2 `2507.20534v2`：32物理页全部文字与32张页面图像，图1—13、表1—6、算法1、Listing1/2、附录全部已读。v2时间2026-02-03、v1时间2025-07-28已核官方版本页。PDF SHA256 `035062b5e1ab865ffad9f90f81d6c8332f8af805063fac54cc6f2cca1fe608b5`。
- Kimi-K2固定提交`1b4022bbb7187cf4011a8bdf0b4cd10e2daa26c4`的README全部文字、表格、示例代码已读。SHA256 `c03aae84ce013a298699fc5ef9be474a825308fddd2c4571da8cd4b6f89af90b`。图片、工具和部署指南链接、LICENSE没有读，不计入通读。
- Muon作者博客全部文章及8张内嵌图已读；HTML SHA256 `4e94982993cf2660a47b059c46edb0729acc6198fc90f1375725b9cf3096aa76`。这是当前快照，虽初发2024-12-08但含后续增补，未假设整篇来自初发版本。
- Moonlight `2502.16982v1`：19页全部文字与图像，包括图1—10、表1—10、算法1、图6完整Python；SHA256 `6b8e3b47da4db09c952a35486c905f416c57081a32b445a36a3744c441b1c7f3`。
- 作者Muon核心`muon.py`全文，提交`5bc6993fe1506fd39d5defe80b5c18c0244100a7`（2025-07-06），SHA256 `1eece0b562f159e88f3a65da9b6ee8d0ab2dd647cf25c88e355d4f262e796e66`。选择K2 v1前的历史实现帮助理解，不称K2实际训练源码。上游代码没有运行。

## 研究输出

- `research/reading/kimi-k2-primary.md`：32页逐页笔记、README阅读、版本差异和证据疑点。
- `research/reading/kimi-k2-muon-primary.md`：矩形极分解/更新RMS/NS推导、博客与固定代码差异、Moonlight19页逐页笔记和历史关系。
- `research/reading/kimi-k2-reading.jsonl`：从上述实际阅读笔记落盘的54条记录（51页+README/博客/源码3份；其中7页参考/贡献为non_tutorial但实际全文已读）。每条附原文/页面hash和真实范围；不是由抓取状态生成已读。
- `research/reading/kimi-k2-evidence.py`与同名JSON：原创CPU证据和结果。
- `research/manifests/kimi-k2-freeze.json`：上述输出与对应参考缓存逐文件SHA；不把下载的git元数据仓库整体计为已读。

## 可教的主线与重要边界

1. 从更新矩阵的形状进入Muon：`O=UVᵀ`作用于梯度动量方向，不是直接令权重正交。矩形满秩RMS为`1/√max(n,m)`，Moonlight/K2乘`0.2√max(n,m)`；作者历史代码乘`√max(1,n/m)`，不是同一缩放。五步NS也不是精确极分解。
2. Moonlight预训练与SFT对照有范围：52%是给定模型/数据/拟合条件下的训练FLOPs估算；Qwen7B的Muon-SFT四项分数均低于Adam-SFT，不能改写为所有模型换Muon微调都提升。权重谱更平是观察，不自动证明全部机制或所有模型更好。
3. K2 QKClip按head分别缩放内容Q/K与旋转Q，保持共享旋转K；同输入/同投影两项都乘γ的等式成立。算法使用旧forward统计在优化器更新后缩放，未来新输入不受同一个硬阈值保证。附录E“谱范数平方”应改讲乘积上界及特殊对齐情形。
4. K2报告总量1.04T/表1043B、激活表32.6B/约32B；384选8的稀疏度48不含共享专家。低活跃参数不等于只需储存32B权重。16PP×16EP得到256卡模型并行组，不是全训练集群只用了256卡的证据。
5. K2的Agent数据有模拟工具与真实代码执行之分，成功轨迹筛选SFT、critic的RLVR反馈和主观rubric偏好分别解释。p13是中心化奖励与log策略比的平方残差目标，不应硬套成PPO/GRPO clipped objective。
6. K2、Moonlight、Linear、K3按各自版本讲：Moonlight已经观察maxlogit增大但并非使用K2的MuonClip；K2有MLA/MoE，不能倒灌KDA hybrid或K3修改。

README与K2 v2多个基线数值不同，未取v1做diff，原因未知。K2报告个别“全部领先”概括与表内数据不符；PaperBench正文Qwen8.2与表13.2、GPQA“至少5点”与Opus74.9/K275.1不一致。Moonlight图10专家组数量图文不一，归一化谱图不提供绝对谱范数。所有疑点在逐页笔记定位，不把勘误列表当作未来读者正文主线。

## 实际核验

在仓库根目录运行：

```powershell
.venv/Scripts/python.exe research/reading/kimi-k2-evidence.py
```

若要另存本批结果，原运行命令为：

```powershell
.venv/Scripts/python.exe research/reading/kimi-k2-evidence.py --output research/reading/kimi-k2-evidence.json
```

Python3.12.10、Torch2.8.0+cpu、float64、单线程，36项通过。独立手算/反例结果：

| 检查 | 实际结果 | 含义 |
|---|---|---|
| 4×2满秩理想极分解 | RMS .5，形状缩放后.2 | 只在对应满秩/理想条件下为恒等式 |
| 同矩阵NS五步 | 奇异值.757765/.697751，缩放后RMS .145675 | 有限迭代不精确正交；未模拟bf16误差 |
| 相同RMS的Adam/Muon方向 | Frobenius距离 .310208 | 幅度匹配不等于更新相同 |
| QKClip固定输入 | 原head0 311.126984→100；head1不变 | 同输入缩放代数成立 |
| 两端输入都翻倍 | head0变400 | 未来输入不是同一阈值硬保证 |
| 固定两响应RL目标 | loss .25→.248004；好响应概率.4→.404809 | 真梯度一次更新，用普通梯度下降演示而非K2训练 |
| BF16全权重+FP32全梯度 | 6.258TB，理想256均分24.445GB | 只含这些项，未计优化器/激活/复制与分片不均衡 |

## 尚未覆盖

博客外链日志/论文、Adam原论文、Moonlight其余仓库、K2未公开数据配方/完整优化器参数组/RL系数/完整训练日志，以及部署指南均未冒充已读或已复现。没有训练模型、下载权重、云GPU、付费API、吞吐/能力测试。采集manifest记录获取时的状态；阅读台账记录之后实际发生的阅读，二者时间含义不同。

本批所有文件冻结。后续Kimi Linear内容制作只写新增`kimi-linear-topic-*`、`kimi-linear-drafts/**`和Lab31，不修改旧Linear冻结包。
