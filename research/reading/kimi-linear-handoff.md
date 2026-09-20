# Kimi Linear 研究包交接

2026-09-20。仅研究交付，未写课程或修改docs/shared/build，605/606及Lab28继续冻结。此包的有界任务已完成。

## 固定来源与实际覆盖

报告固定MoonshotAI/Kimi-Linear提交`8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3`，PDF SHA256：

```text
74f2523f14f52b8a0ba314f8ca3d96d14a1efff2b12aad191e43dd76cc23bf46
```

物理1—28页全文、28张逐页图像均已看；包含正文、图1—7、p15对照伪码、表1—9、126条参考文献目录、贡献页、附录B两项证明、附录C完整代码及附录D。README全部文字/示例已读，远端图片没有单独下载；LICENSE未读。126条文献入口不算126篇原文通读。

FLA固定`f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641`，为2025-11-01之前最后触及naive.py的提交；这是研究时选定的发布时期参照，不声称是模型训练冻结版本。完整读四文件：

| 文件 | SHA256 |
|---|---|
| `fla/ops/kda/naive.py` | `07032850f9bf0b7275fb0bd550e12f18bcaeb50add46361156eb439434526d07` |
| `fla/layers/kda.py` | `535e6903c8dc0a7ff48ed136b876e1d1f2fec21268a7ec7cf8f31c0c9ec95b46` |
| `fla/ops/kda/gate.py` | `db2db891ff4f4285ec9a23042010c7d272083ab5ae68e5d330c06c1b26842b28` |
| `fla/ops/kda/__init__.py` | `1787164aef2b04eff0622f23770efa7dd6b8583c934da9e77608e429d45af9b2` |

没有执行这些上游文件；其依赖的完整kernel、ShortConvolution/RMSNorm实现没读，不扩成全库完成。没有下载模型权重或config，K3来源不属于此包。

## 交付入口

- `research/reading/kimi-linear-primary.md`：逐页表、完整方法逻辑、UT端点修正、源码对照、训练/消融/资源证据及局限。
- `research/reading/kimi-linear-source-records.jsonl`：34条，包括1份报告总记录、28页记录、README和4份代码。并非34篇独立论文。
- `research/reading/kimi-linear-evidence.py` / `.json`：原创CPU算术和真实运行输出。
- `research/manifests/kimi-linear-fla-reference.json`：获取时的4份代码固定提交/URL/SHA；其`acquired_not_read`是获取状态，实际阅读完成状态在上述独立台账。
- `research/manifests/kimi-linear-reading-evidence.json`：28组txt/png的SHA，能检查当前逐页证据缓存。
- `research/reading/kimi-linear-acquire-code.py`：已执行的获取辅助，重新执行会联网；复验算术不需要重跑。
- `research/reading/kimi-linear-record-sources.py`：将完成后的具体逐页笔记转录到JSONL，不负责自动判断“已读”。
- `research/reading/kimi-linear-freeze.json`：本包文件冻结SHA；不覆盖原始`kimi-primary-kimi-linear.json`。

## 32项CPU检查及关键发现

复验命令（仓库根目录）：

```powershell
.venv/Scripts/python.exe research/reading/kimi-linear-evidence.py
```

实际环境Python3.12.10、PyTorch2.8.0+cpu、float64、CPU单线程。无需联网、权重或GPU。32项全部通过：

1. 原创六位置/dk2/dv3/非零初始state，误差修正式与独立显式转移矩阵相同；chunk1/2/3/4/6用三角线性求解得到相同输出和末state，最大差4.440892098500626e−16。chunk4末尾2位置是原创wrapper条件，FLA原参考要求整除。
2. 续算保持一致；改变未来输入不影响过去输出，同时未来输出确有变化；beta0只衰减、标量alpha退化GDN、单位key且beta1精确更新关联并保留正交方向。
3. 对衰减后fast state的重构损失，autograd与手写梯度一致，一次状态SGD等于KDA。例中损失7.881129150101524→1.2609806640162446。这是上下文状态算术，不是模型权重训练。
4. **p14表6的矩阵顺序**与p4式1/表7/FLA不一致：正确`(I−βkkᵀ)D`，调换为`D(I−βkkᵀ)`在给定非标量alpha例中状态差0.36；标量alpha控制差0。
5. **p3区间γ含起点与p25/26 WY归纳末项**不兼容；单步照套最大差0.12。用写入后区间`Γr/Γi`，i=r时为1，与递推、UT和附录C统一。这是符号端点修正，不是更改模型。
6. 原gate的logalpha可到−100及更低；softplus阈值20不代表bounded log-decay。长序列朴素Gamma比值会下溢，教学示例需明确其数值范围，不能替代生产kernel。

其他静态疑点独立记录：p13式12的索引、RoPE旋转记号，p15概略伪码未定义的v_i等。没有据此宣称实际kernel实现错误。

## 写后续正文时要保留的条件

- 一头状态是dk×dv；报告dk=dv128时16384元素，float32为64KiB。不是“只有128维”，也不等于全部缓存。
- 混合3:1来自具体消融选择。48B总参数与3B激活分别解释，不能按3B估算全部权重存储；共用1.4T公平比较与5.7T发布结果分开。
- 主文一些评测指标并非KDA最高，具体例见逐页笔记；8k—1M、Avg@k/PPL评测等条件不可省略。
- p13图7batch1在1M标prefill2.9×、decode2.2×；p16文字写decode2.3×；更大batch6.3×另有条件，硬件/精度/具体batch缺口仍保留。脚本没有复现任何吞吐数字。
- 条件资源例明确虚构配置用于算术：4层，3KDA×16头×128×128 float32 + 1MLA×512元素×2字节/token。4k由16MiB到7MiB，节省56.25%；1M由4GiB到1GiB+3MiB，节省74.9267578125%。未含卷积/权重/buffer，更不是读取了真实HF cache layout。
- 保留1/4全局MLA，渐近prefill仍有二次项，总缓存仍随长度增长。原文core FLOPs代入dh128、C64的代数交点T496，不是实测速度交点。
- 原Linear与K3的bounded gate、输出gate/激活/归一化/缓存实现分别溯源，勿因文件名含kimi_linear而混用。

## 保留未完成范围

本包没有模型权重、GPU/Triton核验、训练/基准复现；没有完整FLA系统审计或126篇被引文献通读。发布权重的准确N/H/MLA rank/cache layout、内部数据配方、原报告未给全的硬件与batch配置继续是未核事实。原Datawhale后续队列仍保留。此包未开始任何课程稿，等root安排。
