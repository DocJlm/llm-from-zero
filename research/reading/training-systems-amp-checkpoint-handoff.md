# AMP/checkpoint 接口研究交接

状态：限定范围研究完成，可备份；不等于 1205/1206 正文或实验已完成。日期 2026-09-20。固定上游为 PyTorch 2.8 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`。

## 交付

- `research/reading/training-systems-amp-checkpoint-acquisition.json`：7 个固定源码/文档文件 URL、字节、行数、SHA；保留首次 2 个 `.rst` 404 与改为 `.md` 的获取事实。
- `research/reading/training-systems-amp-checkpoint-reading.md`：分阶段实际阅读范围、与旧 704 的去重、未读项。
- `research/reading/training-systems-amp-checkpoint-notes.md`：精度对象、scaler 状态机/累积/溢出/scheduler/保存；nonreentrant 的输入、RNG、context、early_stop、元数据边界；逐项固定源码锚点。
- `research/reading/training-systems-amp-checkpoint-teaching-design.md`：原创纸笔与未来有限接口例设计，实际运行尚未实施；不占 Lab 编号，不预填性能或质量。
- 本 handoff 与同前缀 `freeze.json`：5 个交付文件、7 个上游缓存与 5 个本地复用输入的完整身份。freeze 不包含自身以避免自哈希循环；交接消息另给其 SHA。

## 实际完成范围

完整读取 `amp.md` 582 行、`checkpoint.md` 42 行、`grad_scaler.py` 693 行。读取 `autocast_mode.py` 1–430，含完整 autocast 类；examples 1–201、241–288；scheduler 1–265（完整基类，不读全部具体调度器）；checkpoint.py 90–222、328–501、595–911、1042–1181、1445–1586（完整公共接口及采用的 nonreentrant 核心）。未读的 custom autograd、reentrant、sequential、debug 追踪细节、selective checkpoint、底层 native/编译实现均在台账明确。

先全文读旧 `training-upgrade-sources.md` 与 3 条 reading.jsonl；读正式 704 的 21–122 行。随后全文读 Lab32 README，读其 training_upgrade.py 77–113、144–295、330–524。旧网页阅读和旧 CPU 执行仅作为既有证据引用，不算本轮新执行。没有完整审查旧 Lab32 行为/保存验证脚本，未重跑任何旧检查。

本轮只执行获取、文本读取和字节身份核验：**0 Torch 导入、0 模型、0 GPU/CPU 模型前向、0 benchmark、0 上游代码执行**。纸笔演算不是浮点实验。读取源码不构成 API 的设备实测。

## 可直接供作者采用的关键结论

1. autocast、参数存储、叶梯度与 FP32 主权重是不同对象；权重缓存也不能被忽略成绝对没有副本。固定算子表的显式 dtype/原地/out= 例外需保留。
2. 普通 scaler 在 unscale 时记录非有限值；显式 unscale 后 step 不再重新扫描任意用户改动。step 返回值不能判断是否跳过；custom/fused 路径要另核合同。
3. 累积窗口保持同一 S、按整次有效目标数 N 归约，最后才反缩放与裁剪。scaler update 后保存其五项状态，还不等于完整训练恢复。
4. scheduler 由用户推进，不自动感知 skip。按成功更新、尝试或 token 推进是不同预定算法；多个 optimizer 可以各自跳过，共享 scale 不是各自成功标志。
5. nonreentrant 默认可能中途结束重算；`set_checkpoint_early_stop` 是本版上下文接口，不能误写成新版风格 checkpoint 的关键字。函数副作用不保证完整重复一次。
6. 默认 determinism_check 仅比较 shape/dtype/device，并另有保存数量检查，不比较数值或梯度；none 也不等于关闭所有结构检查。
7. RNG 保存覆盖 CPU 加一种从 `*args` 推断的设备类型，可能有该类多个设备；没有通用 kwargs 设备收集、外部 generator/Python 状态回滚或临时新设备保证。context_fn 的两上下文与 autocast 捕获各负其责，默认先采用 eager/空上下文。
8. Lab32 正式 CPU FP32、GPU BF16 入口的旧身份保留；没有 FP16/scaler/scheduler/activation checkpoint。可以借模型和 sum/N 保存结构，不能把旧通过扩称新路径通过。

## 未完成与下一步

没有制作 1205/1206 章节、没有改 Lab32、没有实现新例子，没有新训练或测量结果。没有全面审计 AMP/checkpoint 生态，也没有读取具体 scheduler 类或 AMP native kernels。后续采用某个具体 scheduler、fused optimizer、compile 或多设备路径时，只补读所需范围。

前一批 `training-systems-precision-recompute-*` 两论文冻结包以及所有 docs/labs/旧 freeze 未改。此次仅新增授权缓存与本前缀研究文件；Git 和部署由 root 处理。
