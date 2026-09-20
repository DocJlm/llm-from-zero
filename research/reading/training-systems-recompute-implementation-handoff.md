# Lab68 静态实现交接

2026-09-20。已完成授权的两路最小实现，**尚未执行**，交 root 独立静态审查和首次固定运行。不需要用户追加许可；作者这轮权限仍只到静态实现。

新增文件：

- `labs/68-activation-recompute/config.json`：固定两条符号序列、模型、精度、checkpoint 接口、容差和总预算。
- `labs/68-activation-recompute/mechanism.py`：只复用固定 Lab28 定义；共同初态恢复、两 Block region、纯元信息的外层 hook 观察。
- `labs/68-activation-recompute/run_lab.py`：每路一次更新、阶段与实际完成数、已有 Tensor 证据保存及8类有限检查。
- `labs/68-activation-recompute/README.md`：未运行状态、读者入口、观察边界和失败语义。
- `research/reading/training-systems-recompute-implementation-check.md`：实际静态范围与全部源/依赖 SHA。
- 本交接文件。

关键源身份：config `748b33b2fc312a6023c1f227478cfb8e1ef8bc5e3abd97ae005f402946822447`；mechanism `f2e2b3025a2ba69a83d43bdb0359ca4afa7e38f9ece2cd7d6b65b0b480a8387a`；driver `9e6327a6729c0a32567497c7f1c9588ea10ad49a7f0840e06e00080cfdf5ac80`；README `4cdd4ebc20195d87f4923a8b80be51a940a4180f47f8a9d44b2894c1f141ebe1`。封版设计仍为 `ddc3fecd4fa09b46027e860b35938402f71d63db6fab0a65d97e8f5c46262b1a`，未修改。

作者只执行标准库 AST/JSON/SHA/参数预算核查。两个 Python 文件解析、内存编译通过；没有导入 Torch、导入 Lab68、调用 CLI、执行前后向/更新或新建结果目录。29对象/1936参数/两路16目标与设计一致。此结果不能写成8类实验检查通过。

根审后计划入口是 README 中的：

```bash
python -B -X utf8 labs/68-activation-recompute/run_lab.py --output labs/68-activation-recompute/results/reference-v1
```

Python3.12、Torch2.8.0+cpu；目录必须全新。代码固定 config、原 decoder 和封版设计身份，运行前后记录源身份；没有调种子、shape、精度、容差、GPU或更新次数的 CLI 参数。只加载自己本次写出并核 SHA 的 Tensor 文件，`weights_only=True`。

root 最新两项限定已落实：只比较全部参数梯度，包括 Embedding，未声称实测逐位置边界输入梯度；step 未完整返回时，完成数为0不能证明参数未变，也不允许据此自动重试。F 观察先于输出证据 clone；历史 pack、同点可达集合、空槽与别名边界分开。所有这些是已写实现合同，具体结果仍待首跑。

后续由 root：独立静态审查→唯一固定首跑→审保存证据与实际成本→按结果撰写/接入1206。若发生实现或保存错误，保留原源、已完成量与原异常，再决定修复/额外成本；本交接不批准额外重放。没有修改 Lab67、旧研究/实验、docs 或 Git。
