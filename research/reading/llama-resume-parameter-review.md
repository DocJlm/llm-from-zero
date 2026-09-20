# Lab 46 新增参数账：独立有界审校

日期：2026-09-20。结论：本轮新增代码、README 与教程 §7 的 **42/18 对 48/18** 参数账准确，在声明的独立无 bias 矩阵范围内没有发现阻塞问题。

## 实际范围

完整阅读 `labs/46-llama-routing/mechanisms.py` 的 `parameter_ledger`、`parameter_counterexamples`，以及为理解调用所需的 `example`、`expert`、`route`；完整阅读 `checks.py` 新增 6 项参数检查、`run_lab.py`、README、教程 `research/reading/llama-drafts/llama-routing.md` 的 §7—8 与练习 6 解答。本次没有重新审校整个 Lab 46 的所有位置/路由推导。

实际运行采用项目 `.venv/Scripts/python.exe -B -X utf8 -`，同时设置 `sys.dont_write_bytecode=True`；检查脚本通过标准输入执行，没有新增程序或实验输出。只选择并运行原 `Checks` 中 6 个 `test_parameter_` 测试，全部通过；没有把前任运行的其他 19 项测试计为本次重新运行。

本次另外在内存中调用 `run_lab.observations()`，确认其 `parameter_resources` 与当前 `reference-v2.json` 的对应结构、`parameter_counterexamples()` 结果完全相同。没有调用写文件的 `main()`。被读的代码、README、教程和两个结果文件在检查前后 SHA 均不变；未更改 freeze、Lab 文件或旧结果。

## 42/18 与 48/18 为什么成立

在 `d=2,k=1` 的两个原创结构中：

| 条件 | router 参数 | 单个专家参数 | 所有专家参数 | 驻留合计 | 每 token 使用的参数集合大小 |
|---|---:|---:|---:|---:|---:|
| E=3,h=2 | 2×3=6 | 3×2×2=12 | 36 | 42 | 6+12=18 |
| E=6,h=1 | 2×6=12 | 3×2×1=6 | 36 | 48 | 12+6=18 |

三个专家矩阵分别为 `[d,h]`、`[d,h]`、`[h,d]`，没有 bias；router 是 `[d,E]`，要对全部专家算分。共享的 `.25*x` 为固定运算，没有可学习权重。原实现逐项数张量元素、按真实 top-k 索引数选中专家，因此没有漏掉随专家数变化的 router。

这里的“使用”是本次计算路径涉及的逻辑权重集合，**不是**保证每项梯度非零，也不是两个网络权重身份、表达能力或速度相同。README 和教程已明确只是集合大小相同，不据此宣称等效模型。

假定每项权重 2 bytes，则是 84/96 bytes；实际这些 float64 张量的元素字节和是 336/384 bytes。README 与教程正确区分了这两种数字，也未将其称为进程显存峰值。

## 独立换维度与索引复算

独立核算没有复用 `numel()` 作为期望答案：为 router 建立 `('r', input_index, expert_index)` 标量身份，为每个专家的 a/b/c 分别建立带矩阵名与坐标的身份集合；驻留量取全部集合并集，每 token 用量取 router 与指定专家集合并集。

权重用各自独立分配的张量经转置构造；第一、第二组的四个权重张量都为非连续存储视图。选中索引在交错填充数组上用 `[:,::2]` 取出，三组均为非连续张量，夹在中间的无关 999 值不应被读取。实际结果：

| d/E/h/k | 选中专家行 | 驻留参数 | 每 token 参数 | 整批用过的唯一参数 | 2-byte 条件驻留量 | float64 元素字节和 |
|---|---|---:|---|---:|---:|---:|
| 3/5/4/2 | `[4,1]`, `[0,3]`, `[3,1]` | 195 | 87,87,87 | 159 | 390 | 1560 |
| 5/4/3/3 | `[3,1,0]`, `[2,3,0]` | 200 | 155,155 | 200 | 400 | 1600 |
| 1/7/2/4 | `[6,2,5,0]` | 49 | 31 | 31 | 98 | 392 |

三组均与独立枚举一致。每组把 token 批量重复四次，驻留量不变；把一个 token 改为选中全部 E 个专家，其使用集合大小等于驻留量。

第一组尤其说明“每 token 87 项”不能把三行加成 261 个独立权重：三个 token 共享 router，还重复使用若干专家；整批实际涉及 159 个唯一权重，模型共持有 195 个。原教程关于 batch 复用的解释成立。

第一组另做计数接口的混合 dtype 检查：router float64、a float32、b float16、c float64，实际元素字节和为 `15×8 + 60×4 + 60×2 + 60×8 = 960`，仍保留每项 2-byte 假设下的 390 bytes。接口正确区分元素 dtype 和条件预算。此处仅测试参数计数，**没有**声称 `route` 的混合 dtype 矩阵乘法不经转换即可运行。

## 输入合同与可用边界

新增原测试已检查维度不匹配。独立检查另外实际拒绝了 14 个非法输入：同 token 重复专家、负索引、越界索引、0 token、0 个选择、int32/float/bool 索引、1 维/3 维索引，以及 `bytes_per_parameter` 的 -1、0、True、1.5。

接口要求所有专家同一隐藏宽度，a/b 形状一致，c 对应 `[E,h,d]`，索引为非空 `[tokens,k]` int64、同一行选择互异。它不要求专家编号连续，也不要求 Tensor 连续，上述独立案例已经覆盖。

函数的声明范围是 **independent named tensors**，教程也写了独立矩阵。它没有检查底层 storage 别名或 weight tying，而是按各具名张量的逻辑元素计数；`actual_weight_tensor_bytes` 同样是 `numel×element_size` 的元素字节和，不是 allocator/storage 去重统计。对本实验的独立矩阵，这个口径准确。不要在后续章节把它改称通用共享权重去重器或峰值内存分析器即可；目前不构成需要扩大实现的缺陷。

`selected_indices` 是调用方交给计数器的选路结果，计数函数并不重新执行 router 验证这些索引是否 top-k。当前 `parameter_counterexamples` 确实从实际 `route(...)[3]` 取索引，所以 README 的“实际选中”陈述有调用证据。手工指定索引的独立测试只是验证计数合同，不冒充模型路由结果。

同理，参数计数不需要权重值有限或设置 `requires_grad=True`；它不是对可训练性与前向数值的全能检查。原路由代码另有数值检查，本轮无需把此函数改成另一套路由验证器。

## 复查的六项原测试

```text
test_parameter_count_batch_reuse_not_duplicate_weights ... ok
test_parameter_count_residency_independent_of_k ... ok
test_parameter_counterexamples_include_router ... ok
test_parameter_invalid_shapes_and_selection ... ok
test_parameter_ledger_independent_scalar_identities ... ok
test_parameter_storage_assumption_not_compute_dtype ... ok
Ran 6 tests; OK
```

原标量身份测试在 d=h=2 的对称形状下不能独自证明换宽度正确；本次 d≠h 的两组独立集合枚举补上了这个审校范围。无需为此改写已正确的原测试。

## 审校时文件身份

下列 SHA-256 在本次检查开始与结束时相同：

| 文件 | SHA-256 |
|---|---|
| `labs/46-llama-routing/mechanisms.py` | `69b74ce18b361c9965efaea504c4725574386e646e6eaa110976d99c87875a70` |
| `labs/46-llama-routing/checks.py` | `ff7378d383dd2b0ca00dbc554f6090cd5998d17b25605f79e37f3baef6c5046d` |
| `labs/46-llama-routing/run_lab.py` | `f0cdfb2b4b086334a7cf3daeae01756b2e35b53efb2f9a5513c790ce4a307029` |
| `labs/46-llama-routing/README.md` | `1a0325ab9b87899a22b94730fc562cfcbc14ab53859967bb4fa0785d90e49c7d` |
| `research/reading/llama-drafts/llama-routing.md` | `a207aa70b125da14193af9060b96d47d183438141524fb7597ddf6af4b655bbf` |
| `labs/46-llama-routing/results/reference.json` | `2852ee5a7b65952f67c240302c9eda3842b902bffaa1035f2fbbfa06897d9d50` |
| `labs/46-llama-routing/results/reference-v2.json` | `5a8276731694164543ab1e026ec656b8ea864ce65360fdc953e97a2ed763f4a1` |

本次仅新增此审校记录，未提交、推送或修改其他文件。
