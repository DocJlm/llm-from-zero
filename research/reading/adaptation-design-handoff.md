# 1004 / 1005 与 Lab53：设计交接

2026-09-20，`/root/read_foundations`。状态：**设计待根代理审定，尚未实施Lab53**。仅新增本批 `adaptation-design-*` 文件；原 `adaptation-primary-*` 冻结资料、docs、labs、共享配置均未改，不曾commit/push。

## 审阅入口

- `research/reading/adaptation-design-lab53.md`：两章结构、精确计算与保存约定、独立oracle/负例、资源条件、每章六题。
- `research/reading/adaptation-design-fixture.json`：固定两层网络的全部输入、标签、权重、adapter、rank/alpha、dropout seed、NF4码本、DQ输入生成式与资源场景。
- `research/adaptation-design-check.py`：仅对设计做整数/有理数核算，默认stdout。
- `research/reading/adaptation-design-check.json`：上述设计核验的真实输出，明确列出未检查项。

复验命令：

```powershell
.venv/Scripts/python.exe -X utf8 research/adaptation-design-check.py
```

建议1004 `course-lora-low-rank-updates` / `lora-low-rank-updates.md`；1005 `course-qlora-quantized-base` / `qlora-quantized-base.md`。第十编前三章的实际id由root确定，未建立虚链接。

## 关键取舍

两层人工特征分类MLP，5个有效目标+1 padding，CE总和/5；全量35参数与LoRA22参数同预测起点，各只做一次SGD。模型数值均为有理数常量，无模型seed/数据采样；dropout仅用独立seed5301，固定mask做差分。每个零B/非零B状态计划核81个连续坐标；量化模式每种核46坐标。实际全梯度、update、merge、quantization尚未运行。

NF4与DQ分开两个额外fixture：16数手算块，以及16449数覆盖64/256真实分组与尾块。完整分解一级误差、scale误差、交叉项；不预设双量化总误差一定增加。两个不同的量化merge比较都写明底座起点。原创解释不承诺兼容bnb checkpoint或复现CUDA内核。

恢复只检查新对象的前向重建、base SHA/保存模式、量化metadata与独立Generator的后续mask；无长训练，不重复完整optimizer续训实验。不给GPU速度、峰值显存或分页优化器测量。

## 已核实的设计算术

第一行零B时，第一层preactivation为(7/8,−1/8,3/8,1/8)，logits为(1/2,−1/8,3/32)。DQ手算中心化尺度归一化为(−11/17,−7/17,1/17,1)。

资源场景逐矩阵枚举：Nq=3,407,872、Nfloat=526,592、adapter=163,840；28矩阵、53,248个一级scale、208个二级scale。指定BF16浮点base/adapter/gradient、FP32双Adam状态、无master：静态core=4,777,392B，共享两码本另1,088B。**不含activation、临时张量、allocator等，不是峰值显存。** 原计划中的这些数已由标准库核算通过，没有实例化该decoder。

## SHA256

| 文件 | SHA256 |
|---|---|
| research/reading/adaptation-design-fixture.json | `146958213ffed47a43883d9f63b0be57705cf60e8428267979a61d943364e800` |
| research/reading/adaptation-design-lab53.md | `13cf837a47f2e51e29f13ffb272778ef28af4abf83f7b373cb345a3e323914a7` |
| research/adaptation-design-check.py | `7d34489998bc6fc8076468138fd74a2d8802c0093284c7e3be5e7b29a4ed1fc4` |
| research/reading/adaptation-design-check.json | `aeb5d9f3d286d00a6c7f43cb2336d2b6564a9c0bba27c06bd6d7683ff039e38c` |

待批准后的实际工作：Lab53实现、全参数数值/行为检查、误差与merge反例报告、异cwd/拒覆盖/重建验证、两章全文及12题详解。当前没有任何Lab53结果可计作已通过，也没有新增已验收正文。
