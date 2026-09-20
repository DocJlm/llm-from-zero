# LFM 资源章节定点核查

2026-09-19。原教程：hello-gpu @ 9abf09618682c9c65ad5dfe288ceb9fa06a8e315，`docs/part4-models-agent/chapter19/index.md` 全文读完。本核查只读官方配置全文和模型卡 Model Details 段，不是模型技术报告全文精读。

官方 [config.json](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B/blob/5dd22602c2e9f6a097b1de4c4efe0658b605015c/config.json) 固定提交 `5dd22602c2e9f6a097b1de4c4efe0658b605015c`：32个专家，每token选4个；24层中18个conv、6个full_attention，GQA为32个Q头/8个KV头。副本和SHA见 `systems-lfm-config-crosscheck.json`。

当前 [官方模型卡](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B) Model Details 写8.3B总参数、1.5B活跃参数。因此不能把A1B解释成只选1个专家，更不能仅凭后缀推导精确参数量。上游没有锁定所测GGUF的版本/元数据；本次当前配置核查不能替代其历史权重身份追溯。

其余章内疑点（未复现实证）：第17章交叉引用不对应、3080反推占比搬用于AMD、只看小标准差便断言归因、将微基准平均吞吐称单次延迟。详细逐项记录在 `systems-batch16-gpu03.jsonl`。资源正文应另行根据固定权重、KV/激活和后端条件计算，不能照抄性能或显存结论。
