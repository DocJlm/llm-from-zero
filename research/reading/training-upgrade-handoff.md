# 703–704 与 Lab32：冻结交接

2026-09-20。作者制作、全文审读与 CPU 验证完成；从本交接起冻结这些草稿、实验与正式输出，交 root 独立审校和网站整合。没有写 docs、共享配置、其他代理记录，没有改依赖或冻结的 Lab28/30。

## 页面与文件

- `research/reading/training-upgrade-drafts/designing-controlled-experiments.md` → `docs/zh-cn/course/07-first-training/designing-controlled-experiments.md`；703 / `course-training-controlled-experiments`，先修 702。解释从失败提出不同假设、旧测试集转开发材料、同目标锚点和保留位置 ID 的 8/32 对照、真实未改善结果、不同分词不能直接比较 PPL。
- `research/reading/training-upgrade-drafts/moving-training-to-gpu.md` → 同目录 `moving-training-to-gpu.md`；704 / `course-moving-training-to-gpu`，先修 703 与 413。解释设备/整数输入、FP32 与 BF16 autocast、真实有效目标分母、不等 microbatch 累积、同步计时、条件内存账、完整更新边界恢复与 OOM 排查。
- `labs/32-training-upgrade/`：独立可移植 decoder、两份预登记配置、原始派生数据、完整 README/固定 CPU 依赖、21 组检查、独立复算器、两份正式 checkpoint/报告/逐点 CSV。
- `training-upgrade-design.md` 保留训练前设计；`training-upgrade-sources.md` 与 `training-upgrade-reading.jsonl` 记录真实来源范围；`training-upgrade-independent-validation.json` 与 `training-upgrade-validation.json` 保留实际结果；`training-upgrade-verify.py` 是正文/行为检查入口。

全文件清单、字节数和 SHA 见 `training-upgrade-delivery-sha256.json`，排除自身、生成的 `__pycache__` 与他人文件。

## 可复验命令

在仓库根使用现有环境，无写文件、无 GPU 训练：

```powershell
.venv/Scripts/python.exe -X utf8 labs/32-training-upgrade/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/32-training-upgrade/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/reading/training-upgrade-verify.py
```

第二条会在临时目录真实跑 77＋123 更新，并核对正式 checkpoint 的完整状态；不改正式输出。正文验证器支持草稿位置，也支持 root 移入后的最终目录。显式 `--output` 只创建新文件；实验输出目录也拒绝覆盖。

若需另跑预登记对照，使用一个新的目录：

```powershell
.venv/Scripts/python.exe -X utf8 labs/32-training-upgrade/training_upgrade.py --compare --output labs/32-training-upgrade/outputs/recheck-new
```

## 正式记录与边界

`outputs/formal-20260920/comparison.json` 的 SHA：`038a4ddc2bd2755926bca1a83c5df64463c833367121a234ed785b7a4f07ef9a`。

训练程序 SHA：`58e22a4a699bdf60017322d576499c679c8c408d8b7a82b003744e334d52d43e`。

只改变 history_limit=8/32；两臂同 32 行位置表、同模型布局和真实初始参数、同目标锚点/采样顺序/更新预算。固定 200 更新，各实际呈现 3192 目标。24 篇文字来自 Lab30，16 train、已看过的 8 development，没有新的未见 test。词表 283，训练目标 782，开发目标 392，其中 54 UNK。

| 200 更新 | 训练 NLL | 开发 NLL | 最佳已测点 |
|---|---:|---:|---:|
| history8 | 2.574258223823879 | 5.241078065366161 | 200 |
| history32 | 2.5795080716652636 | 5.293438132928342 | 160 |

长历史没有降低这次总 NLL，不调整 seed 追求预想结果。known 目标长历史较低、UNK 较高，正文用完整 392 目标加权说明，不删除未知目标宣布胜利。单目标锚点监督与 Lab30 所有片段位置监督不同，不能把两个实验曲线当作方法前后成绩。本次也不足以证明短上下文普遍更好。

真实运行条件为 Python3.12.10 / Torch2.8.0+cpu、FP32、单线程。CPU 计时仅记录完整更新段，不含评估/热身/保存；两份报告字段可核查。GPU 速度、峰值字段均为 null。44,608 参数、713,728 bytes 的 FP32 权重/梯度/Adam 两矩是条件原始张量账，排除激活和运行时。

## 已实际通过的检查

- 21 组行为检查：锚点/文档边界/EOS/UNK、保留位置、因果与右 padding、初值/顺序一致、有效分母与 ignored 梯度、不等 3＋3＋1 累积、大 batch 对照及错误均值反例、末批计数、更新清零、恢复/重复恢复、私有 sampler RNG、评估/热身不改轨迹、输出拒绝覆盖、设备与坏输入边界。
- 独立 FP64 函数实现读取保存的 FP32 权重，从原始文本重新构造锚点，对两臂 last train/dev 与 best dev 共 6 组重算。均值最大差约 7.97e−8，未调用生产模型 forward/evaluate 代替复算。
- 实际磁盘 77＋123 与正式 context32 连续 200 步完整 checkpoint 一致，包括优化器、RNG、数据位置、历史与最佳状态。重复恢复、从不同 cwd 调 CLI 到第 78 步、新目录拒覆盖均通过。
- 4 个独立 Python 正文块运行通过；12 个解答逐篇人工审读/核算。脚本只数答案容器，不把数量当正确性证明。
- 缺 CUDA 的命令实际以退出码 2 给出清楚错误。验证器检测有 CUDA 时跳过这一负例，绝不为了检查错误启动 GPU。末次无输出复跑也通过，未覆盖原验证报告。

## 留给 root 与未执行范围

root 接手公式/图片/移动端/导航及全站构建；本批没有运行共享站点检查，也未插入新图占位。

CUDA FP32/BF16 已提供条件命令与静态核查，但没有 GPU 实测、FP16/scaler、多卡、异步 worker/prefetch 或不完整 microbatch 保存。当前 eval batch 默认 32；改大模型出现 OOM 时必须同时检查验证批次，不能只降低训练 microbatch。

没有额外数据/字节分词/容量/多 seed 实验或真实聊天能力评估；这些只作为后续可检验假设。没有新的独立测试成绩。正式 checkpoint 的逐位恢复只在已验证 CPU 合同内成立，CUDA/平台迁移不承诺通用逐位相同。
