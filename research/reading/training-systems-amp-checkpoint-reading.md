# PyTorch 2.8 AMP 与 activation checkpoint：实际阅读台账

状态：限定范围阅读完成，2026-09-20。以下保留分阶段记录；获取文件不计作读过。

固定上游：PyTorch commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`。7 个原文件的 URL、字节数、行数和 SHA-256 见同前缀 `acquisition.json`。首次误用 `amp.rst`、`checkpoint.rst` 返回 404，随后改用确实存在的 `.md`；其余已成功文件未重取。没有导入或执行上游代码，没有调用 Torch、模型、GPU 或 profiler。

## 先查旧记录

- 全文阅读 `research/reading/training-upgrade-sources.md` 与 `training-upgrade-reading.jsonl` 的 3 条记录；这是本次读旧笔记，不把前人的网页阅读和执行当作自己的新执行。
- 定点阅读正式 704 `docs/zh-cn/course/07-first-training/moving-training-to-gpu.md` 第 21–122 行。旧章已解释 autocast、累积后裁剪、CPU FP32 与 GPU 迁移入口；旧研究采用 AMP 基础与累积示例，而非完整 GradScaler 状态机。
- 旧记录明确：Lab32 正式结果是 CPU FP32；不含 FP16、GradScaler、scheduler 或 activation checkpoint。其保存点是完整更新边界。旧结果不能证明本轮新接口的实际行为。

## 本轮已实际读过的固定源码

| 文件 | 实际范围 | 观察与采用范围 |
|---|---|---|
| `docs/source/amp.md` | 1–582，全文 | autocast 与 scaler 是两个组件；算子资格、显式 dtype、原地与 `out=` 操作例外；CPU/CUDA 精度表。其它后端表随全文看过，但本课程不因此扩展所有后端。|
| `docs/source/checkpoint.md` | 1–42，全文 | RNG 保存覆盖 CPU 加一种推断设备类型，不是任意设备、任意外部状态的回滚。|
| `torch/amp/autocast_mode.py` | 1–430 | 完整 `autocast` 类与前置辅助；默认 dtype、嵌套与线程局部状态、退出恢复与权重缓存。431–565 尚未读，不采用自定义 autograd 装饰器。|
| `torch/amp/grad_scaler.py` | 1–693，全文 | READY→UNSCALED→STEPPED；未缩放损失不能补回中间下溢；普通路径反缩放时记录非有限值、step 依据记录跳过；update 与 scheduler 无自动关联；五项 scaler 状态不是完整训练检查点。底层 native 核未读未执行。|
| `docs/source/notes/amp_examples.rst` | 1–201 | 典型调用、反缩放后裁剪、固定 scale 的完整累积窗口；已看到 gradient penalty 开头但不采用该例。202–407 尚未读。|

`torch/utils/checkpoint.py` 与 `torch/optim/lr_scheduler.py` 已获取并定位符号，但截至这条阶段记录尚未逐段阅读。Lab32 源码也尚未在本轮补读；后续只读实际复用边界需要的范围。

## 第二阶段：补齐采用路径

以下实际阅读已完成，替代上表对应的“尚未读”状态；未列入的区间仍未读。

| 文件 | 新增实际范围 | 对应认识 |
|---|---|---|
| `docs/source/notes/amp_examples.rst` | 241–288 | 两个 optimizer 可各自跳过；全部 step 后只调用一次 update。不能从全局 scale 变化推出每个 optimizer 的独立更新事实。202–240、289–407 未读，不采用多 GPU/custom Function 配方。|
| `torch/optim/lr_scheduler.py` | 1–265 | 完整 LRScheduler 基类与其直接上下文辅助；构造时已有初始 step，后续调用推进 last_epoch；只是警告调用顺序，不读取 scaler。266–2160 各具体 scheduler 未读。|
| `torch/utils/checkpoint.py` | 90–222 | 设备类型推断、所选设备 RNG、autocast 状态捕获。无非 CPU tensor 时使用 DefaultDeviceType；不能把网页措辞读成只要没有 CPU tensor 才使用默认值。|
| 同上 | 328–501 | 完整公共 checkpoint 函数、nonreentrant 调用入口与全部参数文档。明确 use_reentrant=False，不依赖省略时当前回退。|
| 同上 | 595–911 | nonreentrant 嵌套/生存期说明、early_stop 上下文、输入保存、frame 与保存数量/元数据匹配。嵌套说明虽已读，课程不因此展开完整嵌套实现。|
| 同上 | 1042–1181 | shape/dtype/device 元数据函数；重新保存张量时触发提前停止；按 backward graph task 重算/解包。|
| 同上 | 1445–1586 | 完整 nonreentrant generator：RNG 快照/恢复、autocast 与 context_fn、输入保存、无梯度环境、首次设备初始化限制、编译边界注释。|
| `labs/32-training-upgrade/README.md` | 全文 | 只把旧报告描述视为既有运行记录；本轮未重跑 21 检查、77+123 续训或两个 200 步分支。|
| `labs/32-training-upgrade/training_upgrade.py` | 77–113、144–295、330–524 | 配置、collate、整个 Block/PortableDecoder/loss/设备与 autocast/evaluate、整个 Trainer、保存和 load。核参数保持 FP32、bf16 的 FP32 scores 子域、更新边界和状态字段。其余区间未读，不声称本轮审完整个 Lab。|

`checkpoint.py` 未读：1–89、223–327 的 reentrant 实现、502–594 的 sequential 包装、912–1041 的 debug 追踪格式实现、1182–1444 的 selective checkpoint；这些不是本轮采用路径。公开函数中的 reentrant 对比文字已读，不能据此标为其实现全文阅读。编译、底层 autograd 和 CUDA/native AMP kernel 没有展开。`autocast_mode.py` 未读尾段保持不变。

工具输出有一次将符号搜索与 README 拼接后截断；之后单独完整读取 README，未用截断输出补足阅读声明。只运行了获取、文本读取与文件身份计算工具，没有运行这些文件的任何函数。

## 发现的教学边界

1. autocast 选择运算 dtype，不等于把模型存储全部转成半精度，也不等于另建 FP32 主权重。内部缓存可能持有转换后的权重，不能据此承诺无临时副本。
2. 普通 GradScaler 路径的 `step()` 返回 optimizer 的返回值，常见的 `None` 不能表示“跳过更新”。自定义或 fused optimizer 路径另有协议，不能照搬普通路径的 Python 调用观察。
3. 显式 `unscale_()` 后再任意修改梯度，不会保证 `step()` 重新扫描非有限值；它会使用这次反缩放记录。书中需把自定义修改的位置与责任说清。
4. 本轮只读接口与实现，不预填 CPU/CUDA 精度、吞吐、内存或保存恢复的实测结果。
