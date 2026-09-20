# Lab47 独立审查

日期：2026-09-20。审查对象为 `labs/47-olmo-training/` 的当前版本；五个文件的 SHA256 见 `olmo-lab47-review-run-v1/review.json`。审查期间这些文件未改变。没有修改实验文件、正文或其他代理的记录。

结论：在这组固定配置与小数组实验的约定内，没有发现阻断使用的错误。本次增加了原检查之外的新输入、gain 导数、独立模型构造器计数和异目录运行证据。它不构成 OLMo 权重加载、推理、语言模型训练或训练配方复现。

## 实际阅读范围

- 完整阅读实验 `mechanisms.py`、`checks.py`、`run.py`、`models.json`、`README.md`。观察：归一化沿整段 Q 投影求 RMS，拆成每头分别求 RMS 会移除跨头偏导；z-loss 仅在有效 target 上求均值；soup 用隐藏单元置换与正数缩放说明参数坐标的重要性；资源表明说了无 bias、未绑输入输出矩阵、两字节元素和局部缓存真正裁剪的条件。
- 完整阅读六份固定官方 `config.json`：OLMo2 0425-1B、1124-7B、1124-13B、0325-32B，以及 Olmo3 1025-7B、1125-32B。精确 revision 与 SHA256 已在实验 `models.json` 中列出，本次同时核对已有来源 manifest 与原始字节。没有读这六个目录的 README、权重或 tokenizer 文件，也没有把构造 meta 模型计作阅读训练实现。
- 本地 Transformers 4.57.6 的 `models/olmo2/modeling_olmo2.py` 仅读 **31–50、124–151、201–228、316–337、395–415** 行：RMSNorm、Attention/MLP/decoder/model/LM head 的构造与对应参数。`models/olmo3/modeling_olmo3.py` 仅读 **46–65、139–168、220–247、339–362、434–454** 行，对应相同构造范围及局部/全局层配置。另对两个 configuration 文件做过类名与若干字段的 `rg` 定位，未读完整配置类，不登记正文通读。
- 已阅读生成的 `review.json` 全文。源码行范围与哈希另存 `olmo-lab47-review-sources.json`；这些局部源码阅读不改变其他项目的通读状态。

## 实际执行

使用项目 `.venv/Scripts/python.exe`，PyTorch **2.8.0+cpu**、Transformers **4.57.6**；脚本为 `research/olmo-lab47-review.py`。命令：

```powershell
.venv/Scripts/python.exe -X utf8 research/olmo-lab47-review.py --output-dir research/reading/olmo-lab47-review-run-v1
```

脚本要求一个此前不存在、位于分配范围内的输出目录。审查种子为 47047，数值实验使用 float64、小张量和一个 CPU 线程。没有下载、网络请求、GPU、模型权重或付费调用。六份模型构造使用本地字典和 `with torch.device("meta")`，没有调用 `from_pretrained()`。构造后逐一断言所有参数和 buffer 都在 meta 设备，随后按参数形状计数并释放对象。

| 固定配置 | Transformers 构造器参数数目 | Lab47 公式 |
|---|---:|---|
| OLMo-2-0425-1B | 1,484,916,736 | 完全一致 |
| OLMo-2-1124-7B | 7,298,617,344 | 完全一致 |
| OLMo-2-1124-13B | 13,716,198,400 | 完全一致 |
| OLMo-2-0325-32B | 32,234,279,936 | 完全一致 |
| Olmo-3-1025-7B | 7,298,011,136 | 完全一致 |
| Olmo-3-1125-32B | 32,233,522,176 | 完全一致 |

还核对输入 embedding 与 LM head 不是同一参数对象；OLMo3 的局部层窗口为 4096、全局层分别为 8/16 层。参数计数分为 embedding、attention 投影、normalization、FFN、LM head 五类，完整分项保存在 JSON。没有借参数数目推断真实设备可用显存或速度。

归一化检查使用新随机 **2×7** 输入、7 维 gain、epsilon=0.03。由 Python 标量和 `math.fsum` 独立组成输出、对输入的完整 14×14 Jacobian、对 gain 的 14×7 Jacobian，再与 autograd 比较；另对输入和 gain 每个坐标做中心有限差分，步长 1e-5。最大误差：

- 输出对标量公式：4.44e-16。
- 输入 Jacobian 对解析式：2.22e-16；对有限差分：5.78e-11。
- gain Jacobian 对解析式：4.44e-16；对有限差分：1.80e-11。

另断言不同样本行间的导数为零，错误 gain 长度与零 epsilon 会被拒绝。这里比较的是教学实现自身的 float64 数学约定；官方 Transformers RMSNorm 会先把输入转 float32。本次没有把两者说成逐比特一致。

损失检查使用新随机 **5×7** logits、三个有效 target 和两个 `-100`、系数 0.031。逐行用标量稳定 logsumexp 构造 CE、z-loss 和合并梯度。CE=1.9001589190547534、z=0.15011635972975848；合并梯度最大误差 **5.55e-17**，忽略行导数严格为零。按一个与两个有效 target 分成两个 microbatch，按有效 token 数加权后与整体损失一致。

参数平均使用新随机 **3 输入、6 隐藏、2 输出**网络与 11 个输入，混合权重 0.35/0.65。隐藏置换与逐隐藏单元正数缩放分别使两个源网络保持相同函数（误差至多 8.88e-16）；参数平均与输出平均的最大差分别为 **2.6117984502093448、6.634491551454628**。这补充了原来的绝对值反例，不证明所有 soup 都有害。四项错误输入（空列表、错误权重和、负权重、参数形状不匹配）实际抛出 ValueError。

谱系检查新建有两层共同前缀、两条支路、重复检查点别名和一条无关支路的 DAG。独立人工和为 `113+17+19+23+29=201`，程序结果一致，未把共同祖先与重复父链重复计费，也没有计入无关的 997 token 支路。缺失父节点、自循环、布尔 token 数和负 token 数都被拒绝。token 账是训练过程的增量账；不会识别数据内容是否重复，也不等于唯一数据量。

最后从新建的 foreign-cwd 目录用绝对路径运行完整 `run.py`：其原有 **18 项检查**通过，整份 JSON 与原有 `runs/2026-09-20-cpu-v1/report.json` **字节一致**，SHA256 为 `623e1fdee485ecf165423bd3d47158d60dfc4d6f05c91663331a0e29f645b681`。随后同一命令再次运行，退出码为 2，错误明确指出输出已存在，原文件字节未改变。

## 边界与剩余事项

- OLMo3 7B 原始 config 中 `beta_fast=32`、`beta_slow=1` 是整数；本地 Transformers 打出“应为 float”的两个警告，但 meta 构造完成。没有篡改冻结配置消除警告。这两项不会改变本次参数计数。
- `resource_ledger` 按六份固定、已经核对过的整数维度工作；不是任意用户配置的完整 schema 验证器。没有断言所有不合法模型维度都会提前报出友好 ValueError。
- 本次没有执行真实 OLMo Attention、KV cache 分配、生成、训练恢复、权重 soup 或 GPU 内存测量。紧凑 KV 的数值仍是“实现确实裁剪局部缓存”的条件估算；meta 参数计数也不是训练内存实测。
- 只审查 Lab47。关联正文、全站构建、移动端、OLMo3 其他实验和完整首版验收仍由对应任务处理。

交接文件：审查脚本、此笔记、来源范围清单，以及 `olmo-lab47-review-run-v1/{review.json,lab-report.json}`。没有 commit、push、建仓或部署。
