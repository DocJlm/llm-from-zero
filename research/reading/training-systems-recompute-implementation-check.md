# Lab68 静态实现检查

2026-09-20。状态：代码已写，**没有执行实验**。本记录对应 root 批准的封版设计 `training-systems-recompute-design.md`，不回写该设计原本的“等待授权”状态，也不把后续授权伪装成原文件内容。

## 实际范围

本次新增并全文静态阅读 `labs/68-activation-recompute/` 的 `config.json`、`mechanism.py`（192行）、`run_lab.py`（365行）和 README。终检再次全文读取三份代码/说明及完整设计；局部回读旧 `labs/28-transformer-block/decoder.py` 126–235行，确认原构造转 CPU float64、Embedding、forward/loss 和参数公式。旧定义在此前相关任务中已全文读271行，本次不重记为新全文。

PyTorch 2.8 API 的证据范围继承封版设计第2、5、6节：固定 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`，checkpoint.py 的公共接口、early_stop、输入保存器、内层 hooks 和 RNG/context 段，以及 graph.py 的 saved_tensors_hooks 合同。没有新下载、没有把协作笔记算成本轮原论文全文。

写入范围仅 Lab68 四文件和本记录/交接两文件。没有改旧实验、上游缓存、设计、docs 或 Git。

## 真正执行的静态工作

使用现有 `.venv/Scripts/python.exe -B -X utf8 -`，只导入标准库 `ast/hashlib/json/pathlib`，读取文件、解析 JSON、计算 SHA、做整数预算算术。对两个 Python 源做 `ast.parse` 和 `compile(tree, ..., 'exec')`，只生成内存中的代码对象，**没有 exec、没有 import Lab68 模块、没有 import torch**。

| 静态项目 | 本次结果 |
| --- | --- |
| 两个 Python 文件 AST 解析与编译 | 通过；不代表运行通过 |
| assert 节点 | 两文件均0，运行检查不会依赖可被 `-O` 删除的 assert |
| backward 调用位置 | driver 1处，机制文件0处；实际调用次数尚未知 |
| optimizer.step 调用位置 | driver 1处，机制文件0处 |
| retain_grad / autograd.grad 调用位置 | 两文件均0 |
| checkpoint 调用 | 显式 `use_reentrant=False, preserve_rng_state=True, determinism_check="default", debug=False` |
| early_stop | 使用 `set_checkpoint_early_stop(True)` 上下文，不传不存在于所用版本的 checkpoint early_stop 关键字 |
| 实施预算 | 两路各8目标，共16；两次原前向/loss/backward/step；0 FD、0验证前向 |
| 参数算术 | `56+64+2×(288+552+32)+16+56=1936`；对象 `2+2×12+2+1=29` |
| 声明的最终检查 | 恰好8类；当前运行通过数没有产生 |
| 结果目录 | 终检时 `labs/68-activation-recompute/results` 不存在 |

这次标准库静态核算的终端调用退出码为0；没有模型、优化器、Profiler、trace、性能计时或 GPU 调用。没有以查看 `--help` 为由导入实现。

## 逐段对照设计

共同起点由独立 `detach().clone()` 数值快照和递归容器复制保存，包含 model/buffer、梯度 None、空 optimizer、train 状态和 CPU RNG。两路都在构造与加载之后最后恢复 RNG；checkpoint 路径没有采用普通路径更新后的参数。旧模型本身先按固定默认 FP32 初始化、再转 CPU FP64，未重写 Block。

两层 Block 合为一个 region，Embedding 和 final norm/head/loss 留在区域外。region 只读固定模型并追加标量进入/正常返回事件，不由日志影响 Tensor 数值。原前向后，调用默认非重入反向图，不能把早停时缺少函数尾部返回事件判为错误。代码记录和检查原前向与反向阶段；不会访问 `_saved` 属性触发额外解包。

F 观察发生在 loss 产生、外层 hook 上下文退出之后，输出证据 clone 与 backward 之前。观察器返回共享存储的 detached packed 对象，仅保留其弱引用和标量元信息。F 的临时解引用只在观察过程中存在，不进入报告；forward 函数返回后才复制输出证据。共同初态的独立副本此前已经存在，但从未把这组指定的外层 packed 存储集合称为整个进程内存。

历史槽载荷、F 时可达槽、F 时去重存储分别记录；dead 对象不靠历史地址加入存储并集。非空存储按同一时点的 `(device, data_ptr, nbytes)` 分组，空容量槽不由零地址推断别名。只附指定参数/buffer/输入/边界与输出的同点别名。checkpoint 的最内层 hooks 遮盖区域内部保存，外层结果不能解释成完整激活或分配器峰值。

数值检查只比较本来就要生成的两次更新证据：全部 logits/loss、29个参数梯度、全部一步后参数和 AdamW 状态；RNG/buffer 精确核对。Embedding 梯度包括在内；**没有保存或实测逐位置 boundary_input 梯度**。默认 determinism_check 的结构检查也没有被当成数值等价证明。

记录先登记 attempted，再调用计算，完整返回才登记 completed。每路记录和已完成证据由 driver 直接持有；槽事件与 region 事件逐条追加。保存各具名文件最多尝试一次，不重跑数学；失败时继续保存尚未尝试的已有证据和成功文件身份。若 step 抛错，报告明确“可能已有部分参数/状态变化，未回滚，不能直接自动重试”；未完成的梯度/状态副本没有承诺完整。

## 未验事项

以下均须由 root 完成独立静态审查后首次固定执行才能知道：PyTorch 实际接受调用与序列化、两路输出/梯度/更新误差、具体重算进入与正常返回数、实际 pack 槽/别名/字节、文件读回及8类运行检查。当前没有实测结果或节省比例，也没有新故障注入、Dropout 或多设备验证。

## 源身份

| 文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `labs/68-activation-recompute/config.json` | 1249 | `748b33b2fc312a6023c1f227478cfb8e1ef8bc5e3abd97ae005f402946822447` |
| `labs/68-activation-recompute/mechanism.py` | 8747 | `f2e2b3025a2ba69a83d43bdb0359ca4afa7e38f9ece2cd7d6b65b0b480a8387a` |
| `labs/68-activation-recompute/run_lab.py` | 20971 | `9e6327a6729c0a32567497c7f1c9588ea10ad49a7f0840e06e00080cfdf5ac80` |
| `labs/68-activation-recompute/README.md` | 7242 | `4cdd4ebc20195d87f4923a8b80be51a940a4180f47f8a9d44b2894c1f141ebe1` |
| 依赖：`labs/28-transformer-block/decoder.py` | 12945 | `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1` |
| 依赖：`research/reading/training-systems-recompute-design.md` | 18337 | `ddc3fecd4fa09b46027e860b35938402f71d63db6fab0a65d97e8f5c46262b1a` |
