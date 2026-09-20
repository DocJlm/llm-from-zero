# Lab72 静态实现作者检查

2026-09-20。范围是 `labs/72-data-parallel-training/` 的四个新文件。**本轮只有源码、配置和文档，尚无模型或通信结果。** 没有导入 Torch/model/run_lab，没有调用 CLI、worker、模型、交叉熵、反向、优化器或 Gloo，也没有创建 results 目录。下述“通过”只指明示的静态检查。

## 实际资料读取

已全文阅读以下五份既有资料，不把其中记录的上游论文、源文件通读计为本人的新通读。没有重新下载上游，也没有重复 DDP 论文实验。

| 文件（`research/reading/`） | 本轮范围 | SHA256 |
|---|---|---|
| `training-systems-ddp-notes.md` | 全文 94 行 | `4b142cc30a4b81326e195aa373e4e7502c62bf0e74552ae5608515efd6a97531` |
| `training-systems-ddp-design.md` | 全文 103 行 | `d05e81de885c8d40402a74fa0bc8deadf77351025ff4cf121d5b0d95d44a48a1` |
| `training-systems-ddp-design.json` | 全文 129 行 | `c7f1863fa5b26b1a8fc7e5906074f43870a8baa013c30747d1c44c424d7ba2e5` |
| `training-systems-ddp-execution-design.md` | 全文 | `140c3f82e9d92f1411f26ca12f6a91af6280e9a176dadca5f393116884604146` |
| `training-systems-ddp-independent-design-review.md` | 全文 | `adcfe97e24920a147bdd5ed37c7a89e663a880eaa71d292523fb44dbcdb93955` |

本轮另实际阅读固定 PyTorch 提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7` 的 `.references/training-systems-collectives/pytorch/distributed.md` 第 53–96 行：Windows prototype、CPU/Gloo 选择，以及本地 FileStore 的 `file:///d:/...` 格式。其完整缓存 SHA 为 `bb02a2d73440ff6e646c55f90ce19e68f7e6b88772ec1050ce6180f5d1d35f2e`。这些行支持初始化方案，不证明当前构建已成功建立连接。DDP 构造同步、Reducer 默认平均和 no_sync 的源证据继承上述已读笔记及独立审查；本轮没有重读这些完整源文件。

## 设计落地

模型三个 Parameter 共 `24+24+6=54` 个标量，以字面值直接创建；不调用随机 Embedding/Linear 初始化再覆盖。每个案例另起模型和普通 SGD。rank 1 的构造前偏移为 1/8，构造后与 rank 0 字面值精确比较；这属于既定 DDP 初始化观察，不添加额外运行臂。

CE 明确使用 `[-1,6]` 类别轴，再恢复 `[B,3]`。两个候选微批共用由 SUM 归约得到的窗口 N；各自反向 `P*S/N`。第一微批 forward/backward 均在 no_sync 范围内，第二微批同步累积梯度，保存完整梯度后才 step。全零 mask 通过有限 CE 乘零保持图连接。整组 N=0 仅有静态跳过分支，固定两例均不进入。

全批参照直接拼四行，从自己的完整 mask 计数，并在 `run_reference()` 中写 `loss_sum / n`；rank 则在 `run_rank_case()` 中写 `world_size * loss_sum / n`。共享逐位置 CE、模型和证据记录，不共享求和/缩放实现。

作者末次审读发现早期草稿将两条 loss 路径放进同一个带 multiplier 的助手，这与设计要求的归约独立性不充分一致。已经在首次运行前拆开；没有数值失败、重跑或调参。最终 AST 明确比较了两处不同表达式，并核共享 `token_losses()` 不包含 loss_sum、denominator 或 multiplier。原设计、输入和预算均未改动。

成功路径固定两份参照后一次 spawn 两个 worker，两例合计 10F、10B、6 次 SGD 调用、22 次有效目标呈现、48 个物理 CE 位置。两例不是连续两步；6 次 step 分属于六份模型副本。显式分母归约共四个 rank 侧调用，不能据此声称全部底层网络消息只有四条。

## 生命周期和保存的静态审读

- driver 顶层只有标准库。数值分支才加载 Torch 与仓库内固定 model.py。只读 `--verify` 没有模型导入或 worker 路径，不执行保存目录中的 Python。
- 每个 F/B/step 先记 attempted，函数正常返回立即记 completed，再转为独立数字快照。若快照失败，外层普通异常记录仍保留已完成调用；step 未正常返回不等于绝无部分权重变化。本实现不会自动重试。
- 父进程、两个 rank 各有进度文件；完成例单独保存且拒覆盖。成功清单绑定 config、sources、run、三份进度和六份完成例，共 12 个文件。来源清单绑定 model.py/run_lab.py/config.json 与五份研究合同。README 不是数值生成来源。
- 父进程创建 ASCII 临时子目录，使用其中尚不存在的 FileStore 文件。固定方案不使用 TCPStore/libuv，不探测端口，也没有探测通信。
- 进程组超时为 60 秒；父进程在两个参照完成后、第一 worker 启动前建立同一个 120 秒截止。两次 join 使用剩余时间。超时只处理本次持有的两个进程；terminate/join 的共同 5 秒以及必要 kill/join 的共同 5 秒属于额外有限清理宽限，不增加模型调用预算。
- 只有自己的 worker 均退出，才清理本次创建且解析路径复核过的 store 文件及空目录。没有递归删除。意外文件、符号链接或存活 worker 导致保留并报错。
- 保存核验同时检查两 rank/两例、完整 54 维梯度和更新、初值同步、SGD 关系、mask/分母、CE 加权关系、计数、exit code、连接与清理身份。SHA 服务来源追溯，不声称自带清单具有外部抗篡改能力。

磁盘故障、强杀、尚未返回函数的局部数组及任意分布式恢复均不在保存完整性承诺中。本实验没有恢复运行臂。

## 实际静态检查

初版作过一轮标准库 AST/JSON/SHA 检查；末次独立归约修订后又检查一次，均未导入实现模块。最终一轮实际结果如下：

1. 两份 Python 源码均能 `ast.parse`，没有依赖 assert 的运行判定；CLI 另有非 assert 的 `__debug__` 入口拒绝。
2. driver 顶层 import 为标准库；对 12 个保存核验相关函数做 AST 范围检查，没有 import，也没有 Torch、worker、load_runtime、execute 名称路径。结合完整源码审读确认核验调用只读文件与已存值算术。
3. config 的 model、optimizer、DDP、rows、cases、loss、comparison、budget、runtime_limits、storage 共 10 组与固定 design.json 精确相同；5 份合同 SHA 全吻合。
4. 仅用 JSON 形状/整数计数得到 54 参数、A `[5,1]`、B `[5,0]`。未求 logits、CE、梯度或参数更新。
5. final reference/rank loss 两表达式 AST 正确且分开；共享 CE 助手不包含归约变量。
6. config 实际 SHA 与源码常量相同；四源最终身份如下。检查时 results 目录不存在。

| 文件（`labs/72-data-parallel-training/`） | 行数 | 字节 | SHA256 |
|---|---:|---:|---|
| `model.py` | 54 | 2323 | `778a65289a3d26b29959e3d76a7dc3d6636f1417a85d7268a4267af4b3544950` |
| `run_lab.py` | 672 | 35610 | `853ca0aa0abe5f992e8fff31363bf4c8388daedbd25d034e70472c82245ad868` |
| `config.json` | 266 | 6223 | `7ce8d2c30cfb88057372c847b7efc1e38bc75296314d6fdb72daec99c68a8c06` |
| `README.md` | 131 | 9842 | `a8bf1ba6f4795dbe287086451915aa41667d21cc4df4ea72088776dc9e915d78` |

## 尚未验证

没有 loss、误差、F/B/step、Gloo 连接、Windows FileStore、worker 退出、截止清理或保存 CLI 的实际运行成绩；没有 GPU、吞吐、重叠或扩展性结论。静态条件齐备并不等于首次 CPU 执行必然成功。应先独立审查与备份，再由根代理决定既定唯一首次执行；若机械失败，保留原来源和已完成成本，不在本包中自动修好重跑。
