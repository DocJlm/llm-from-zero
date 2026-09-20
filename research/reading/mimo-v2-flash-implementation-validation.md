# MiMo-V2-Flash三篇与Lab 19：制作和验证范围

日期：2026-09-19。任务范围由根代理分配，本文只覆盖V2-Flash固定版本，不代表MiMo整个家族的最新资料复核。

## 阅读与版本

- 原报告 `arXiv:2601.02780v2`，2026-01-08，31页；已完成文字、全部页图、公式1—9、图1—8、表1—10及附录A—C的阅读。之前的逐段笔记和JSONL原样保留，详见 `mimo-v2-flash-v2-full-reading.md`、`mimo-v2-flash-v2-reading.jsonl`。
- 本次补读官方模型 `config.json`，HF commit `1afd314a2406c282e0956375c34a676501c78649`，SHA256 `3f04b3a6c7edc7062e2501dd83a7726c73a1a0383494c7dd4a8a9ab6ca046d79`。完整配置与来源保存在 `mimo-v2-flash-config-evidence.json`。HF API用于解析固定commit，只下载配置；没有下载权重、执行远程代码或宣称阅读模型前向源码。
- 配置确认48层中39个SWA与9个GA，第一层稠密FFN；SWA 8个KV头，GA 4个，K=192、V=128；sink仅局部启用。另有 `attention_value_scale=0.707`、量化与部分RoPE字段。本实验明确没有实现这些完整层行为。报告初始训练参数和发布配置默认参数不自动视为同一阶段。

## 交付内容

模型专题、原文带读、CPU实验页各6道详解练习。模型页解释7B稠密到V2混合MoE不是单一参数规模变化；带读检查32B结构消融的适用范围、训练阶段、反向KL及停止梯度、表7退化项、MTP测量和Agent附录；实验页从可手算输入进入代码及独立验证。复杂公式分行，三页共14个展示公式块。

Lab 19只有Python标准库。`mimo_v2_arithmetic.py`实现sink、因果窗口位置、条件KV预算、反向KL、单样本冻结系数代理梯度和三token精确期望；`check_examples.py`包含16组检查；README列完整运行方式、预期值、单位和边界。

## 实际执行

1. `python -X utf8 labs/19-mimo-v2-flash/check_examples.py`：16组全部通过，无最终警告。曾发现Windows子进程默认编码与父进程UTF-8不一致，已让子进程显式使用 `-X utf8`、父进程显式UTF-8解码；修复后重跑通过。
2. CLI实际生成 `research/reading/mimo-v2-lab19-run/report.json`。sink三点、因果窗口、3种KV长度、MTP缓存与KL各项均有真实算术结果。报告中的inputs是构造值，不是模型训练、推理或速度测量。
3. 梯度独立验证：KL重新计算的中央有限差分；冻结权重及优势后重算代理损失的有限差分；改变采样分布后精确枚举期望。cache另用逐层逐位置枚举，不仅复制闭式公式。丢弃测试构造两个token均越界的反例；clamp无法通过。
4. `node research/reading/mimo-v2-check.mjs`：仅三页frontmatter、18个details解答、KaTeX严格解析、成对公式分隔符、不可见字符与局部链接验证。通过；脚本可在草稿或正式文件存在时读取对应版本。不会写catalog或构建站点。

正式移动后的文件哈希和解析结果记录在 `mimo-v2-flash-freeze.json`，供根代理接入前后对照。

## 未执行与待根代理接入

未运行共享catalog、全站build、共享测试或浏览器；未修改导航、index、依赖；未部署。根代理负责集成后桌面/390px阅读、公式横向溢出、搜索、前后篇及本地进度/书签验收。

未复现MTP验证内核及其接受长度定义、推理速度、完整训练/采样引擎、R3、领域教师或ORM。报告未完整公布MOPD阈值/系数/教师与数据配比、预训练集群成本和吞吐测量条件。正文保留这些缺口，不用缩小算术实验冒充完整模型复现。

此前Datawhale相关教程的图像/外链余项继续保留既有队列；本次有界专题制作没有取消原通读范围，也未开始额外上游大本。
