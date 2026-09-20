# Lab72 静态实现交接

2026-09-20。四个实现文件已稳定，**尚未执行**。交根代理接收/备份及独立代码审查；首次数值执行仍由根代理另行安排。作者交接后停止修改这些字节，不操作 Git 或正式网站。

## 交付身份

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `labs/72-data-parallel-training/model.py` | 2323 | `778a65289a3d26b29959e3d76a7dc3d6636f1417a85d7268a4267af4b3544950` |
| `labs/72-data-parallel-training/run_lab.py` | 35610 | `853ca0aa0abe5f992e8fff31363bf4c8388daedbd25d034e70472c82245ad868` |
| `labs/72-data-parallel-training/config.json` | 6223 | `7ce8d2c30cfb88057372c847b7efc1e38bc75296314d6fdb72daec99c68a8c06` |
| `labs/72-data-parallel-training/README.md` | 9842 | `a8bf1ba6f4795dbe287086451915aa41667d21cc4df4ea72088776dc9e915d78` |
| `research/reading/training-systems-ddp-lab-author-check.md` | 7485 | `6d014fd92ebbae08cceb57ef74be21aac029f60d1c236fac85489bbbb33cac59` |

完整实际读取范围、五份固定研究合同身份与静态检查细节见作者检查。五份 notes/design.md/design.json/execution-design/independent-design-review 已全文阅读；额外上游只定点读固定 PyTorch distributed.md 第 53–96 行，不把协作笔记中的整篇论文阅读记为本人新通读。

## 已实现的最小目标

54 标量 bigram、CPU float64/Gloo、两个独立案例 A `[5,1]` 与 B `[5,0]`，每 rank 两微批。构造前 rank 1 加 1/8，构造同步后核全部初值。CE 类别末轴展平；图连接空微批；全窗口计数 SUM；候选反向 `P*S/N`；第一微批 F/B 同属 no_sync；最后保存全部梯度再一次 SGD。

父进程先各做一份全批参照，再只 spawn 一组两个 worker，各执行两例。参照与候选各自直接写求和/分母表达式，只共享逐位置 CE 与记录。作者封版前发现并拆除了早稿共享 multiplier 缩放助手；这是纯静态修订，无数值运行或输入调整。

既定一次成功运行预算是 **10F/10B/6step/22 有效目标呈现/48 物理 CE 位置**。没有额外热身、随机数据、差分、采样、验证训练或恢复臂。22 包括参照的重复呈现，6step 分属于多个模型副本。

生成驱动顶层标准库；核验分支纯 JSON/SHA 与保存值算术，不导入 Torch、模型、worker 或结果目录代码，不重新求 CE。完整坐标对照和生命周期共同决定成功。进度文件保存 attempted/completed，普通异常保留已有数字快照；失败不自动重试。

## 连接、截止与清理选择

实现使用父进程创建的 ASCII 临时子目录和其中尚不存在的 FileStore 文件。Windows 本地 URI 由 Path.as_uri 得到 `file:///C:/.../store`；不经过 TCPStore/libuv，不预先探测通信。创建前条件、实际 URI、运行环境、退出状态均拟记入结果。文档和构建标志不代表实际连接已经成功。

进程组超时 60 秒。共同 worker 截止 120 秒在两份参照完成之后开始，不给第二次 join 重置时间。父进程只处理本次持有的两进程；terminate/join 另有共同 5 秒，必要 kill/join 另有共同 5 秒行政清理宽限，不增加数值调用预算。只在所有自己的 worker 已退出且路径核对成立时 unlink 本次 store 并删除空目录；不递归删除，不处理其他进程/文件。意外内容保留并报错。

## 实际核验与未验范围

两源 AST、10 组配置与固定设计精确比对、五合同 SHA、54 参数/两例 mask 整数计数、12 个只读辅助范围、两处独立归约表达式均已通过标准库静态检查。最终四源 SHA 与本表相同，results 目录不存在。

**本轮实际 Torch 导入 0、CLI 0、worker 0、F/B/step 0、通信 0。** README 保留未执行状态；没有填入误差、loss 或通信成绩。首次执行、Windows/Gloo可用性、超时回收和保存核验 CLI 都尚未验证。同步边界 JSON 状态也不等于已经验证恢复训练。

下一步仅需独立静态审查及备份；通过后按现有唯一首次计划执行并保留真实成功或失败。不要为只读身份核对运行模型，不因结果不如预期追加超参或运行分支。
