# Gemma 3n 有界研究交接

日期：2026-09-20。只写获分配的 gemma3n 研究前缀和私有参考快照；未改 docs、共享配置、已冻结 Lab34，未发布。

本轮产物：`gemma3n-primary.md` 为逐来源结论与未决项；`gemma3n-image-review.md` 为7张实际查看的图；`gemma3n-reading.jsonl` 为29条真实范围记录（全文、重复映射与部分阅读分开）；`gemma3n-evidence.py/json` 为已运行的原创建模算术和字符串实验。`research/manifests/gemma3n-*.json` 保存网页/图片、固定源码、四模型仓库、官方切片表、公开API版本和SHA；获取清单本身不声称全文阅读。

可复验命令（项目根目录）：

```text
.venv/Scripts/python.exe -X utf8 research/reading/gemma3n-evidence.py
```

默认只向stdout输出。可用 `--output 新文件.json` 独占创建，已存在目标会报错而不覆盖。依赖为已有 Python3.12.10、torch2.8.0+cpu、Jinja2 3.1.6；只用CPU做224/1024字节的view反例，其余为标准库算术/模板渲染。无需JAX、Transformers环境或模型权重。源快照必须还在私有.references；此脚本是研究复算器，尚非面向读者的独立实验包。

已完成的关键核对：

- 官方概览、发布技术博客、模型卡、发布页全文与图；E2B-it HF README全文，另3卡片完整diff去重。
- 官方 MatFormer Notebook全部40 cell源；官方切片CSV全部16配置；JAX3n六文件全文；Transformers配置/processor/音频特征提取全文和模型/缓存选定类。
- 复算E2历史text/core恰为4,456,156,768/1,905,495,648。图标2.55B与两张embedding总量对齐，实际PLE lookup单表约2.013B。
- 公开HF API存储参数统计E2为5,439,438,272、E4为7,849,978,192；当前实现删除共享层闲置K/V导致文本构造计数另变，不能混同发布时记录。
- 真实CPU验证16行配置结构、前缀FFN等价、PLE lookup/onehot/唯一行缓存等价、18/19跨层来源、条件KV算术、view存储反例、IT模板纯文本/system/多轮/图音占位/非法角色行为。
- 独立复验、文件拒覆盖、异cwd、快照SHA和台账字段检查见 `gemma3n-verification.json`。

未完成/未知：受限config/tokenizer文件未取得；没有独立Gemma3n技术报告可确认；未通读MatFormer/AltUp/LAuReL/USM原论文；未通读音频所有底层类、timm视觉源码或JAX测试；未做音视频/权重实测；Notebook总数与公开API差异尚不能完整归因（相差537,395,136，与主embedding差64）；音频/视觉/适配器未逐张量拆总数。保留这些边界，不能写成Gemma全家族或3n训练流程完全复现。

后续覆盖入口：发布列表的Gemma4/Unified/MTP、Translate、Med、Scope2、Function、T5v2、Vault、Embedding等；另实际读了DiffusionGemma概览用于发现离散扩散分支。除root另读Gemma4外，不由此次入口盘点自动增加分支完成数。

冻结文件清单及SHA：`gemma3n-delivery-sha256.json`；它不包含自身，包含本轮研究文件、版本manifest与私有快照，仅作内部交接，不要求提交.references。
