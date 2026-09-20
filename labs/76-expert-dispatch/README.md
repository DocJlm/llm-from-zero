# Lab76：一条 token 派给两个专家，怎样合回原位

四条 token 各有一个二维向量。路由表已经选好了每条 token 要找的两个专家，也给好了门权。这个实验只解决后半件事：把向量送到专家所在位置，整理成专家连续处理的行，算完再送回原 token；反向时把多条专家路径的输入梯度加回来。

**当前状态：首次固定参照与候选各1F1B已完成，33对输出/损失/梯度通过既定容差，本次最大绝对差0；一次异地工作目录只读核验通过。** 原包在`results/reference-v1/`，7组698条细项保留。下面的路由与360B是事前输入关系，实际中间数组和消息另保存在report。`config.json`历史design状态不改；没有实际网络或参数更新。

## 这一次固定做什么

- 4 条原 token、4 个无 bias 线性专家，每专家一个 2×2 矩阵，共 16 个独立参数。
- owner 0 持有 token 0/1、专家 0/1；owner 1 持有 token 2/3、专家 2/3。owner 是一个进程内的逻辑分区，没有创建进程或通信组。
- 每条 token 给两个不同专家，共 8 张派工单。路由固定，不训练 router，不执行 TopK、容量丢弃、padding 或共享专家。
- 专家 3 没有派工单，其参数仍存在，梯度要保留为完整 2×2 零数组。owner 1 还有专家 2 的工作，所以没有测试整个 owner 为空，也没有零长度 EP split。
- 输入按行列表存；矩阵轴为 `W[expert][out][in]`。标准库候选使用 Python `float`（binary64），参照显式使用 PyTorch CPU `float64`。

完整数值输入与独立的门权矩阵 P 在 `config.json`。每条路由的 ID 为 `2*token+slot`，下表是固定输入关系，尚不是运行结果。

| token | 原 owner | 两条 `(expert, weight)` |
| --- | --- | --- |
| 0 | 0 | `(0, 0.25)`、`(2, 0.75)` |
| 1 | 0 | `(1, 0.5)`、`(2, 0.5)` |
| 2 | 1 | `(0, 0.75)`、`(1, 0.25)` |
| 3 | 1 | `(0, 0.5)`、`(2, 0.5)` |

用列向量写，路径输出 `z_te=W_e x_t`，最终 `y_t=Σ_e w_te z_te`。损失只取给定上游 G 与 Y 的内积 `L=Σ_tj G[t,j]Y[t,j]`，没有 mean 分母，没有学习质量含义。两条路径不会把原始 token 或训练目标数翻倍。

## 两层排列和最后的加法

候选实际移动携带 route ID 的行记录：

1. 每个 source 按 `(destination, expert, token, slot)` 打包，并记录对每个 destination 的 split。
2. 每个 destination 按 source 0、source 1 拼接收到的块，再按 `(expert, source, token, slot)` 排成专家连续的行。
3. 专家算完 z，在这里乘一次门权。先用第二层 inverse 恢复接收次序，再按反向 split 返回 source；最后用第一层 inverse 恢复原派工顺序。
4. 同一 token 的两条带权输出相加。最后这一步是多对一 SUM，不是一个可逆置换。

排列约定为 `new[i]=old[p[i]]`，inverse 满足 `inverse[p[i]]=i`。本例 owner 0 的第二层排列不是自逆；不能图省事把同一索引再用一次。每个中间缓冲都保存完整 route ID、token/expert/owner/门权关系，检查的不只是索引范围。

反向发送未乘门权的 G。在专家处使用前向保留的门权，先形成 `weighted_g=w*g`，再计算：

```text
dW_e 的本路径贡献 = weighted_g x_t^T
dx_route           = W_e^T weighted_g
```

dW 在专家处按全部派工求和，dx_route 逆向回到 source 后按原 token 求和。不除以 top-k、专家负载或 owner 数，也不再乘一次门权。完整追踪行保留了输入和缓存字段供检查；逻辑消息载荷单独声明，不把整个 Python 记录的大小当作网络字节。

## 参照怎样保持独立

参照在完整 X 与全部 W 上计算 4×4 共 16 个 token-expert 行输出，用独立写出的完整 P 矩阵乘权归并，再调用一次 `torch.autograd.grad`。它不读取候选的寻址、排列或矩阵 helper；P 不从候选派发表生成。配置检查只负责核两份手写输入相符。

参照保留所有专家输出，包括没有派发的专家 3；其输出乘 P 的零列后仍在图里，保证 dW3 是真实返回的零 tensor。候选只算 8 条选中路径，空专家的零 accumulator 保留形状，不执行假的空专家矩阵乘法。

正式对照只用同一 fixture：参照 1F+1B、候选 1F+1B，共 2F+2B，其中一次 autograd、一次解析反向、0 参数更新。两路径的行计算量不同，不能把它们当公平速度比较。没有随机、有限差分、特殊函数或真实通信，也不增加第二个输入。

比较完整 Y 的 8 个标量、L 的 1 个、dX 的 8 个、dW 的 16 个，合计 33 对。每对先要求有限，再检查 `abs(candidate-reference) <= 1e-12 + 1e-12*abs(reference)`。错误、None 或没执行不能改写成成功的零。

## 360 B 究竟数了什么

固定路由有 5 条跨 owner、3 条本地路径。每条路径每个向量含 2 个 float64，所以远端向量单方向共 `5×2×8=80 B`。给定门权随前向 X 一起发送并保留到反向，只发送一次。

| 方向 | 向量角色 | 事前固定的远端发送账 |
| --- | --- | --- |
| 前向去专家 | X 和给定门权 | 80 B + 40 B |
| 前向回 source | 已带权输出 | 80 B |
| 反向去专家 | 未带权 G | 80 B |
| 反向回 source | dx_route | 80 B |

合计 320 B 向量与 40 B 门权，共 360 B。这是预先定义的逻辑远端发送模型，真实网络调用为 0。本地路径不计，接收不再重计；route ID、索引、split 元数据、协议、缓冲复制、router 梯度与 expert-DP 同步都没计入。因此它不是完整训练通信量，更不是实测带宽、耗时或设备内存。

生成时会逐条记录四个方向各 8 个消息的 role/route ID、sender/receiver、实际对应的保存向量和逻辑发送字节，再从这些消息求总账，不直接把 360 写成计算成果。

## 运行与只读核验

要求 Python 3.10 或以上及 PyTorch 2.8.0 接口，使用普通执行模式，不支持 `-O`。只有生成参照时导入 Torch，所有张量显式放在 CPU；程序保存完整 Python、Torch 和平台信息。此实验不会安装依赖、下载权重、调用 GPU 或租用服务。

从项目根目录使用一个不存在的新目录：

```powershell
python -B labs/76-expert-dispatch/run_lab.py run --output labs/76-expert-dispatch/results/my-first-run
python -B labs/76-expert-dispatch/run_lab.py verify --result labs/76-expert-dispatch/results/my-first-run
```

异地工作目录调用时，把脚本及结果路径写成绝对路径。配置与固定合同始终按脚本位置解析。存在的输出目录会在导入机制模块之前被拒绝，不覆盖旧结果。

成功包有四文件：`input.json` 保存固定原字节，`report.json` 保存完整输入、所有中间行和输出、33 对比较及计数，`progress.json` 在成功时与报告相同字节，`manifest.json` 保存结果和源文件身份。每路径的 forward/backward 分别记录 attempted/completed；一次 autograd 与一次解析反向另列，不能与路径 B 计数相加当成四次反向。

`verify` 只读取当前受信任的标准库检查源码与保存 JSON，核 SHA、完整数组形状、路由/顺逆布局/复制关系、计数及 33 对已存数值的误差。它不会导入 Torch、候选或参照，不重新派发、不做矩阵乘法或反向，也不执行结果目录 Python。它不能单凭这些关系重新证明所有计算正确，更不是数字签名或恶意包防护系统。

## 检查与失败保存范围

固定七组检查为：配置与独立 P；完整 route ID、两层排列和 inverse；负载/split/空专家；Y 与 L；dX 与 dW；工作与逻辑载荷账；来源和完整结果身份。完整报告保留逐项明细与原始 33 对值，不只保存最大误差。

源码/config 与设计 Markdown、设计 JSON、研究 notes 三合同绑定生成身份；README 不绑定，所以可以更新当前成果说明。源码或合同改变后，旧结果需使用对应原版本核验，不能给旧值换盖新身份。

共享 progress 在机制运行前建立。逐路径阶段、候选逐行缓冲和贡献、已取得的参照 tensor-list 都逐步保存；普通异常会尽力写 `failure.json`，包括失败阶段、调用计数和 traceback，不重新计算或重试。此前成功保存的文件保留。非有限数组会被 `allow_nan=False` 拒绝，不替换为零；此时完整坏数组可能无法写入 JSON，失败标记与最后一次有效进度是可用记录。硬终止、断电、磁盘故障或失败处理也无法写盘时，不保证恢复全部内存状态。

作者交接时只做源码静态检查；后续首次固定数值执行范围见首段和原始报告。没有执行故障注入。原始材料的真实阅读范围见 `research/reading/training-systems-expert-parallel-reading.md`；本实验是原创线性专家语义例，不是 Megatron MoE 后端的 CPU 移植或性能复现。
