# 1709 · 页面数字复核（2026-12-09）

本轮[复核程序](part17-lab123-sources.py)和[结果](part17-lab123-sources.json)复用现有归档。核对[四页文档清单](../manifests/assistant-resource-docs-v1.json)、资源报告的五处来源，以及页面使用的汇总文件。不将哈希检查当作通读。

- [Qwen2-VL 固定配置](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct/blob/895c3a49bc3fa70a340399125c650a463535e71c/config.json)的 raw 网页入口首次未取得，改查版本文件页，并实际读本地已核摘要的配置。语言宽度 1536、查询头 12、KV 头 2、层数 28。对照 [Transformers v4.57.3](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/qwen2_vl/modeling_qwen2_vl.py)本地行 440–445、482–489、515–523、1251–1257 的投影、缓存更新和语言头。按 2 个 KV 头算每层缓存，不能把查询头数直接代入。
- 读 [PyTorch 2.9 meta 设备](https://docs.pytorch.org/docs/2.9/meta.html)开头元数据说明和 [CUDA 内存管理](https://docs.pytorch.org/docs/2.9/notes/cuda.html#memory-management)区分张量用量与缓存分配器管理范围的段落。重新执行原算术核查脚本，报告和建议切分表均与原件同字节。没有重新构造模型或测量设备峰值。
- 对照原 48 条文字输入记录和 12 条图像输入记录。两种文字总长度为 17,851 和 18,692。带相邻段后 10 题变长、14 题变短。六组图像记录逐组比较总长差 119，其中图像占位差 117。这里读取已经生成的处理器记录，未运行新分词、图像编码或前向。
- 逐项对照 936 个任务与 UI 取用的状态、角色、分配、尝试次数和审核状态。汇总中 2 项机械通过、2 项失败、932 项未尝试，6 次实际启动，模型质量栏仍为空。没有用作者的机制控制来估计模型质量。旧 B 听核依据为[用户明确回复](../../labs/114-multimodal-evidence/material-b-v1/material-review-v2.json)，本轮未播放音频。
