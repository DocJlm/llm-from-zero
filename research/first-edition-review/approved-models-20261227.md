# 批准范围里的模型家族、原文和实验

2026-12-27。根据[项目约定的模型与研究覆盖](../PROJECT.md)与[内容合同](../EDITORIAL.md)，从作者库 6b86facae 的正式目录按家族追查。下面 29 行是查阅分组。OpenAI 行含推理和开放模型，Gemini 与 Gemma 分列，Ai2 的三条线分列，Meta Muse 单列。嵌入与重排共用 BGE 专题，有不同的实验。Qwen Math 归入数学以便每篇只数一次。**不能把行数当成独立厂商数、已读论文数或完成百分比。**

表内给出每组的一条查阅路线。链接保留文件名，方便在本地搜索。每行第二列的专题都应能分别通到同一行的带读和实验。实验用于追问其中一个机制，可能是本书的缩小例子，运行范围以各实验记录为准。不能据此宣称复训原模型、重跑论文榜单或核实同一品牌的全部版本。

| 家族或任务 | 代表专题 | 原文带读 | 配套实验 | 需要分清的问题 |
| --- | --- | --- | --- | --- |
| OpenAI | [gpt6-factuality](../../docs/zh-cn/models/gpt6-factuality.md) | [gpt62-system-cards](../../docs/zh-cn/papers/gpt62-system-cards.md) | [factuality-units](../../docs/zh-cn/labs/factuality-units.md) | 按回答和按断言计错，分母怎样改变排序 |
| Claude | [claude-repairs](../../docs/zh-cn/models/claude-repairs.md) | [swe-test-scope](../../docs/zh-cn/papers/swe-test-scope.md) | [repair-submissions](../../docs/zh-cn/labs/repair-submissions.md) | 同一任务能尝试几次，最后交哪一份补丁 |
| Gemini | [gemini](../../docs/zh-cn/models/gemini.md) | [gemini-1-5](../../docs/zh-cn/papers/gemini-1-5.md) | [gemini](../../docs/zh-cn/labs/gemini.md) | 长输入下能定位与能解题用什么证据区分 |
| Gemma | [gemma-4](../../docs/zh-cn/models/gemma-4.md) | [gemma-4](../../docs/zh-cn/papers/gemma-4.md) | [gemma-4](../../docs/zh-cn/labs/gemma-4.md) | 图像和声音增加的输入位置怎样进入缓存核算 |
| Llama | [llama-history](../../docs/zh-cn/models/llama-history.md) | [llama-3](../../docs/zh-cn/papers/llama-3.md) | [llama-supervision](../../docs/zh-cn/labs/llama-supervision.md) | 把词表和训练阶段与监督位置对照，另查第四代路由 |
| Meta Muse | [meta-muse](../../docs/zh-cn/models/meta-muse.md) | [muse-spark-evaluation](../../docs/zh-cn/papers/muse-spark-evaluation.md) | [card-ballots](../../docs/zh-cn/labs/card-ballots.md) | 核清是单次回答、并行候选还是聚合交卷 |
| DeepSeek | [deepseek-v3](../../docs/zh-cn/models/deepseek-v3.md) | [deepseek-v3](../../docs/zh-cn/papers/deepseek-v3.md) | [deepseek-mechanisms](../../docs/zh-cn/labs/deepseek-mechanisms.md) | 同一个词元经过哪些专家，哪些状态需要缓存 |
| Qwen | [qwen-hybrid-state](../../docs/zh-cn/models/qwen-hybrid-state.md) | [qwen3](../../docs/zh-cn/papers/qwen3.md) | [qwen3](../../docs/zh-cn/labs/qwen3.md) | 对齐首发系列与后续结构，按分片区分存储和激活 |
| Kimi | [kimi-k3](../../docs/zh-cn/models/kimi-k3.md) | [kimi-k3](../../docs/zh-cn/papers/kimi-k3.md) | [kimi-k3](../../docs/zh-cn/labs/kimi-k3.md) | 长文中哪些是候选位置，哪些会实际参与计算 |
| MiMo | [mimo-v2-5-6](../../docs/zh-cn/models/mimo-v2-5-6.md) | [mimo-v2-6](../../docs/zh-cn/papers/mimo-v2-6.md) | [mimo-evidence-ledger](../../docs/zh-cn/labs/mimo-evidence-ledger.md) | 从投影张量反查头数，按层核长文开销 |
| GLM | [glm53](../../docs/zh-cn/models/glm53.md) | [sao](../../docs/zh-cn/papers/sao.md) | [index-pool](../../docs/zh-cn/labs/index-pool.md) | 分组索引能否取回原位置，奖励如何分摊 |
| MiniMax | [minimax-m4](../../docs/zh-cn/models/minimax-m4.md) | [mflashkv](../../docs/zh-cn/papers/mflashkv.md) | [lookahead-kv](../../docs/zh-cn/labs/lookahead-kv.md) | 区分预取、共享与实际使用的缓存项 |
| 混元 | [hunyuan-hy4](../../docs/zh-cn/models/hunyuan-hy4.md) | [hunyuan-hy4](../../docs/zh-cn/papers/hunyuan-hy4.md) | [index-reuse](../../docs/zh-cn/labs/index-reuse.md) | 区分选址复用与数据复用，核对历史可见范围 |
| Seed | [seed-2x-agents](../../docs/zh-cn/models/seed-2x-agents.md) | [seed-2x-evidence](../../docs/zh-cn/papers/seed-2x-evidence.md) | [belief-query](../../docs/zh-cn/labs/belief-query.md) | 工具观察与任务结束时交付的产物怎样分别评分 |
| Mistral 与 Ministral | [mistral-small-models](../../docs/zh-cn/models/mistral-small-models.md) | [ministral3](../../docs/zh-cn/papers/ministral3.md) | [shop-count](../../docs/zh-cn/labs/shop-count.md) | 比较视觉占位、窗口与蒸馏，分开估计权重和缓存 |
| Phi | [microsoft-phi](../../docs/zh-cn/models/microsoft-phi.md) | [phi-vision-budget](../../docs/zh-cn/papers/phi-vision-budget.md) | [patch-budget](../../docs/zh-cn/labs/patch-budget.md) | 一张图切成多少块，怎样改变输入预算 |
| SmolLM | [smollm](../../docs/zh-cn/models/smollm.md) | [smollm-training](../../docs/zh-cn/papers/smollm-training.md) | [count-model-parameters](../../docs/zh-cn/labs/count-model-parameters.md) | 从语料混合到模型规模，检查参数量怎样算 |
| SmolVLM | [smolvlm](../../docs/zh-cn/models/smolvlm.md) | [smolvlm](../../docs/zh-cn/papers/smolvlm.md) | [smolvlm-views](../../docs/zh-cn/labs/smolvlm-views.md) | 固定原图改变切图方式，再比较输入长度与输出 |
| OLMo | [olmo-3](../../docs/zh-cn/models/olmo-3.md) | [olmo-3](../../docs/zh-cn/papers/olmo-3.md) | [olmo-training](../../docs/zh-cn/labs/olmo-training.md) | 训练不同阶段的语料与目标各有什么变化 |
| Tülu | [tulu-post-training](../../docs/zh-cn/models/tulu-post-training.md) | [tulu-3](../../docs/zh-cn/papers/tulu-3.md) | [glm45-reward-gradients](../../docs/zh-cn/labs/glm45-reward-gradients.md) | 比较示范、成对偏好和可验证奖励的训练信号 |
| Molmo | [molmo-grounding](../../docs/zh-cn/models/molmo-grounding.md) | [molmo-pixmo](../../docs/zh-cn/papers/molmo-pixmo.md) | [card-points](../../docs/zh-cn/labs/card-points.md) | 按点、对象或跨帧身份计算定位结果 |
| Pythia | [pythia](../../docs/zh-cn/models/pythia.md) | [pythia](../../docs/zh-cn/papers/pythia.md) | [checkpoint-observer](../../docs/zh-cn/labs/checkpoint-observer.md) | 在同一训练轨迹上比较检查点和学习进度 |
| TinyStories | [tinystories](../../docs/zh-cn/models/tinystories.md) | [tinystories](../../docs/zh-cn/papers/tinystories.md) | [tinystories-audit](../../docs/zh-cn/labs/tinystories-audit.md) | 约束有没有同时满足，评测是否覆盖完整回答 |
| Granite | [granite-41-42](../../docs/zh-cn/models/granite-41-42.md) | [granite-41-42](../../docs/zh-cn/papers/granite-41-42.md) | [reading-room-turns](../../docs/zh-cn/labs/reading-room-turns.md) | 比较模板保留的轮次和最后一条用户消息 |
| Nemotron | [nemotron-h](../../docs/zh-cn/models/nemotron-h.md) | [nemotron-h](../../docs/zh-cn/papers/nemotron-h.md) | [strip-block-search](../../docs/zh-cn/labs/strip-block-search.md) | 混合层序和裁剪实验能支持哪些延迟判断 |
| 嵌入与重排 | [bge](../../docs/zh-cn/models/bge.md) | [bge-m3](../../docs/zh-cn/papers/bge-m3.md) | [notice-reranking](../../docs/zh-cn/labs/notice-reranking.md) | 分开算候选召回与重排名次，避免只看最终列表 |
| 偏好与奖励 | [pairrm](../../docs/zh-cn/models/pairrm.md) | [llm-blender](../../docs/zh-cn/papers/llm-blender.md) | [answer-order](../../docs/zh-cn/labs/answer-order.md) | 交换两个回答的位置，比较偏好方向和位置影响 |
| 代码 | [bigcode](../../docs/zh-cn/models/bigcode.md) | [starcoder2](../../docs/zh-cn/papers/starcoder2.md) | [code-hole](../../docs/zh-cn/labs/code-hole.md) | 同一处空缺怎样转换成不同训练前缀 |
| 数学 | [qwen-math](../../docs/zh-cn/models/qwen-math.md) | [qwen-math](../../docs/zh-cn/papers/qwen-math.md) | [whole-boxes](../../docs/zh-cn/labs/whole-boxes.md) | 核对答案、解题路径和候选预算 |

## 同组其他专题

与上表取并集，按目录文件名恰好覆盖 103 个模型专题。以下只列有多个专题的组。分组服务于查找，同一个专题还可能涉及其他任务。

- **OpenAI**　[gpt-oss](../../docs/zh-cn/models/gpt-oss.md)、[gpt-early](../../docs/zh-cn/models/gpt-early.md)、[gpt4-to-omni](../../docs/zh-cn/models/gpt4-to-omni.md)、[openai-reasoning](../../docs/zh-cn/models/openai-reasoning.md)、[gpt5-routing](../../docs/zh-cn/models/gpt5-routing.md)
- **Claude**　[claude-constitutional](../../docs/zh-cn/models/claude-constitutional.md)、[claude-vision](../../docs/zh-cn/models/claude-vision.md)
- **Gemma**　[gemma-history](../../docs/zh-cn/models/gemma-history.md)、[gemma-3n](../../docs/zh-cn/models/gemma-3n.md)
- **Llama**　[llama-4](../../docs/zh-cn/models/llama-4.md)
- **DeepSeek**　[deepseek-r1](../../docs/zh-cn/models/deepseek-r1.md)、[deepseek-shared-history](../../docs/zh-cn/models/deepseek-shared-history.md)
- **Qwen**　[qwen3](../../docs/zh-cn/models/qwen3.md)
- **Kimi**　[kimi-linear](../../docs/zh-cn/models/kimi-linear.md)、[kimi-k2](../../docs/zh-cn/models/kimi-k2.md)
- **MiMo**　[mimo-7b](../../docs/zh-cn/models/mimo-7b.md)、[mimo-v2-flash](../../docs/zh-cn/models/mimo-v2-flash.md)
- **GLM**　[chatglm-glm4](../../docs/zh-cn/models/chatglm-glm4.md)、[glm45](../../docs/zh-cn/models/glm45.md)、[glmv](../../docs/zh-cn/models/glmv.md)、[glm5](../../docs/zh-cn/models/glm5.md)、[glm51-glm52](../../docs/zh-cn/models/glm51-glm52.md)
- **MiniMax**　[minimax01](../../docs/zh-cn/models/minimax01.md)、[minimax-m1](../../docs/zh-cn/models/minimax-m1.md)、[minimax-m2](../../docs/zh-cn/models/minimax-m2.md)、[minimax-m2-followups](../../docs/zh-cn/models/minimax-m2-followups.md)、[minimax-m3](../../docs/zh-cn/models/minimax-m3.md)、[minimax-h3](../../docs/zh-cn/models/minimax-h3.md)、[minimax-music3](../../docs/zh-cn/models/minimax-music3.md)、[minimax-speech](../../docs/zh-cn/models/minimax-speech.md)
- **混元**　[hunyuan-large](../../docs/zh-cn/models/hunyuan-large.md)、[hunyuan-dense](../../docs/zh-cn/models/hunyuan-dense.md)、[hunyuan-a13b](../../docs/zh-cn/models/hunyuan-a13b.md)、[hunyuan-turbos](../../docs/zh-cn/models/hunyuan-turbos.md)、[hunyuan-t1](../../docs/zh-cn/models/hunyuan-t1.md)、[hunyuan-hy3](../../docs/zh-cn/models/hunyuan-hy3.md)、[hunyuan-ocr](../../docs/zh-cn/models/hunyuan-ocr.md)、[hunyuan-image](../../docs/zh-cn/models/hunyuan-image.md)、[hunyuan-video](../../docs/zh-cn/models/hunyuan-video.md)、[hunyuan-audio](../../docs/zh-cn/models/hunyuan-audio.md)、[hunyuan-3d](../../docs/zh-cn/models/hunyuan-3d.md)、[hunyuan-world](../../docs/zh-cn/models/hunyuan-world.md)、[hunyuan-mt](../../docs/zh-cn/models/hunyuan-mt.md)
- **Seed**　[seed-thinking](../../docs/zh-cn/models/seed-thinking.md)、[seed-oss](../../docs/zh-cn/models/seed-oss.md)、[seed-adaptive](../../docs/zh-cn/models/seed-adaptive.md)、[seed-code](../../docs/zh-cn/models/seed-code.md)、[seed-continuous](../../docs/zh-cn/models/seed-continuous.md)、[seed-formal-math](../../docs/zh-cn/models/seed-formal-math.md)、[seed-vision](../../docs/zh-cn/models/seed-vision.md)、[seed-image](../../docs/zh-cn/models/seed-image.md)、[seed-video](../../docs/zh-cn/models/seed-video.md)、[seed-audio](../../docs/zh-cn/models/seed-audio.md)、[seed-spatial](../../docs/zh-cn/models/seed-spatial.md)
- **Mistral 与 Ministral**　[mistral-early](../../docs/zh-cn/models/mistral-early.md)、[mistral-general-models](../../docs/zh-cn/models/mistral-general-models.md)、[magistral](../../docs/zh-cn/models/magistral.md)、[mathstral](../../docs/zh-cn/models/mathstral.md)、[codestral](../../docs/zh-cn/models/codestral.md)、[devstral](../../docs/zh-cn/models/devstral.md)、[leanstral](../../docs/zh-cn/models/leanstral.md)、[pixtral](../../docs/zh-cn/models/pixtral.md)、[mistral-ocr](../../docs/zh-cn/models/mistral-ocr.md)、[voxtral](../../docs/zh-cn/models/voxtral.md)、[voxtral-realtime](../../docs/zh-cn/models/voxtral-realtime.md)、[voxtral-tts](../../docs/zh-cn/models/voxtral-tts.md)、[voxtral-3](../../docs/zh-cn/models/voxtral-3.md)、[codestral-embed](../../docs/zh-cn/models/codestral-embed.md)、[shieldstral](../../docs/zh-cn/models/shieldstral.md)
- **OLMo**　[olmo-history](../../docs/zh-cn/models/olmo-history.md)
- **Granite**　[granite-4](../../docs/zh-cn/models/granite-4.md)、[granite-early](../../docs/zh-cn/models/granite-early.md)
- **Nemotron**　[minitron](../../docs/zh-cn/models/minitron.md)、[nemotron-latent-width](../../docs/zh-cn/models/nemotron-latent-width.md)

## 查一项能力时另走一条路

- 先查[偏好与奖励](../../docs/zh-cn/course/10-finetuning/preferences-and-reward-models.md)中的建模条件。PairRM 比较的是一对回答的位置与偏好。想确认产出的是标量还是续写分布，再查 Tülu 的输出头和 Qwen Math 的奖励模型。分数不自动等于答对概率。
- 做检索时，[只看候选召回](../../docs/zh-cn/labs/reading-room-retrieval.md)与上表的重排实验应分别核对。某篇文档没进入候选列表，重排器在给定候选中再准确也无法补回它。
- 开放模型的结构与产品评测要分开。读 GPT 系列的开放模型时，另查[公开权重带读](../../docs/zh-cn/papers/gpt-oss.md)和[参数与存储实验](../../docs/zh-cn/labs/gpt-oss.md)。推理阶段的计算量可从[推理方法原文](../../docs/zh-cn/papers/o1-learning-to-reason.md)进入。厂商没有公开的架构、训练数据和路由细节继续保留未知。
- [Smol Training Playbook 对读](../../docs/zh-cn/papers/smollm-training.md)与 [Ultra-Scale Playbook 对读](../../docs/zh-cn/papers/ultrascale-pipeline.md)各有具体的采用段落。两份带读和表中其他原文仍按各自标出的范围解释，不能把查阅位置折算成整篇通读。

本表的来源版本、页面入口和分组由[配套程序](approved-models-20261227.py)核对。它只验表中实际列出的路径、目录关系与成品 HTML 中的直接跳转，同时列出专题原有的 sourceChecked 日期和来源数量。日期字段的含义取决于该篇的版本说明，遇到局部更新还要查文章和对应读记，不能当作整篇最后一次通读日期。
