# 13.03 来源笔记：KV 缓存中四种不同的长度

2026-09-21。有限一手来源补读，固定 Transformers `v4.57.6` 提交 `753d61104116eefc8ffc977327b441ee0c8d599f`。版本继承 13.01 研究台账，本轮不重新审计 release，也不把固定版本称为当前最新版。精确读取范围、去重记录与 SHA-256 分别见同目录 `inference-kv-cache-source-reading.md`、`inference-kv-cache-source-manifest.json`。

本轮仅阅读两个官方文档的完整文字/代码块和 `cache_utils.py` 的指定完整类；没有导入上游代码、运行模型、旧 Lab、采样或性能测试。文档示例中的输出全部属于上游示例，不能当成本项目结果。

## 先从重复计算讲起

对于参数与前缀条件不变的因果自注意力，旧位置不应受未来 token 影响。因此逐步生成时，可保留各层已处理位置的 K/V，下一步只为新输入计算新的状态，再让新 query 读取允许访问的历史 K/V。缓存的是每层的 K/V 状态，不是注意力分数或最终答案。预填充仍要处理提示词的多个位置；“只需最后一个 query”应放在缓存已建立、逐 token 解码的语境里。[官方概念说明](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/cache_explanation.md#L19-L63)

官方用每步二次/线性比较说明收益，适合解释“重算整个前缀的稠密 attention”与“只算新 query 对历史”的差别。不要推广成缓存让每步所有计算都成为常数、让整个生成任务成为线性，或精确预测墙钟速度。官方公式把 mask 写成分数乘法；若教程采用加性 mask，应明确屏蔽位置取负无穷/足够小值，不能把普通分数乘 0 当成 softmax 后概率为 0。这里是数学解释，不是对某个 attention kernel 的源码审计。

## 动态与静态：先确定容量，不等于已经分配张量

普通 `DynamicLayer` 第一次更新先记录输入 K 的 dtype/device，创建空张量，再执行 `torch.cat([old, new], dim=-2)`。后续更新继续沿序列轴拼接并把新 Tensor 重新绑定到 `self.keys/values`。方法文档说 update in-place，是缓存对象内容的更新；具体 K/V 数组追加路径是 `torch.cat`，不能解释为始终在同一个预留数组末尾写入。[完整类](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L84-L164)

普通 `StaticLayer(max_cache_len=C)` 的构造函数只保存 C，基类将 keys/values 留为 None。首次 `update` 才调用 `lazy_initialization`，从输入 K 取得批量、缓存头数、head dimension、dtype 与 device，分别分配形状 `[B,H,C,D]` 的 K 和 V 零数组。之后按 `cache_position` 在序列轴 `index_copy_`，保持这两份数组的静态地址；相关设备还提供赋值后备路径。`Cache.early_initialization` 可显式提前触发分配。因此本版本宜写“静态缓存事先规定最大容量，通常在首次更新时分配该层完整容量”，不写“创建 StaticCache 对象的瞬间就已分配全部 KV”。[StaticLayer](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L248-L354)；[提前初始化](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L783-L796)

`DynamicCache(config=...)`/`StaticCache(config=..., max_cache_len=...)` 是层容器，会按配置建立 full/sliding/chunked 层对象。普通动态缓存不传配置或初始数据时，连层对象也会随 `update(layer_idx)` 延迟添加；传入 `ddp_cache_data` 则会在构造过程中更新并填充。不能拿一种构造分支代表所有构造行为。`StaticCache` 的 **类全文** 已读，证据不是仅凭某个构造签名。[DynamicCache](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L910-L1028)；[StaticCache](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L1031-L1107)

## 四个量要分开

| 量 | 普通 full-attention 路径 | 滑窗/静态路径为什么不能混用 |
|---|---|---|
| 已累计处理位置数 N | 连续处理时等于过去输入位置数；padding 位置也占位置 | 滑窗丢弃旧项后 N 仍继续增长 |
| 当前持有的 K/V 逻辑序列长度 | DynamicLayer 通常为已处理长度 | StaticLayer 为容量 C；动态滑窗仅保留最近尾部 |
| 为当次 attention 返回的 K/V 范围 | 更新后过去 T 加本次 q | 静态可返回整段容量；滑窗多 token 更新可返回比长期保留部分更长的临时 full states |
| 本次真正允许读取的位置 | 由因果、padding 等 mask 约束 | 有数组槽不表示可以读取；容量空槽、padding、未来位置或窗外位置仍须屏蔽 |

官方自定义循环给出的二维输入 `attention_mask` 为 `[B, past_length + new_length]`，它需要覆盖过去与当前输入；这不是承诺每个 backend、每种 cache 的最终内部 attention mask 都是这个形状。`get_mask_sizes` 提供的 `(kv_length, kv_offset)` 正是在提醒调用者：返回宽度和起点会随层类型改变。本轮没有读取最终 mask 构造器与具体模型 forward。[循环接口说明](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/cache_explanation.md#L65-L80)；[容器接口](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L798-L822)

普通动态层在更新前计算 mask 尺寸时，令 `q=cache_position.shape[0]`，返回 `(T+q,0)`；普通静态层返回 `(C,0)`。静态数组中尚未写入的零 K/V 不会自动变成“无注意力”：零分数在 softmax 中仍可能获得非零概率，所以有效位置必须由正确的 mask 管住。[DynamicLayer 尺寸](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L123-L138)；[StaticLayer 尺寸](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L340-L354)

版本细节：普通静态层的 `get_seq_length()` 用第一 batch、第一 head 中非零 K 槽数量推断占用；它没有独立维护一个通用有效 token 计数器。若人为构造全零 K 或异构 padding，不能把这个实现宣传为绝对可靠的语义有效长度。章节最好用显式的“已处理位置/下一写入位置”说明循环，而不要把一条 `get_seq_length()` 返回值推广为所有层的相同含义。

`cache_position` 表示本次输入的缓存位置：已有 N 个已缓存位置、处理 q 个新位置时，使用 `[N,...,N+q−1]`；它不会因为 token 是 padding 就跳过该位置。它不等于每条样本有效文字 token 数，也不能仅凭缓存文件把它当成所有模型 `position_ids` 的定义。StaticLayer 使用传入位置写槽；缺少位置时的后备 `arange(new_length)` 服务源码注释所述旧模型/交叉注意力场景，不能指导一般手写增量循环每步都从 0 覆写。[cache_position 文档](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/cache_explanation.md#L133-L142)；[静态写入](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L319-L338)

## 滑窗与混合层：官方概念表不等于具体保留数组

`DynamicSlidingWindowLayer` 每次先把旧尾部与新输入拼起来，当次返回这份完整拼接结果；在正常窗口 W≥2 的条件下，属性只留下最后 W−1 个位置的切片供下一步使用。`get_seq_length()` 返回 `cumulative_length`，不是这个切片的长度。已读代码可直接看到切片表达式，但没有测量它的底层 storage；不能将“逻辑保留 W−1 项”直接转换成真实常驻内存上限。[完整类](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L167-L245)

动态滑窗在更新前取 `offset=max(N−W+1,0)`；若已有累计长度 N≥W，返回 attention 宽度 `W−1+q`，否则 `N+q`。官方文档或类 docstring 的 `min(seq_len,W)` 是整体概念说明，不应冒充此版持久属性逐行精确 shape。

`StaticSlidingWindowLayer` 实际容量 `C=min(max_cache_len,W)`；未满时在槽内写入，满后一次来一个位置时滚动、覆写尾部并 copy 回原数组；多 token 或跨窗的 prefill 路径可能先产生/返回更长的 full states，同时只 copy 最近 C 项进长期数组。它的 `get_seq_length()` 也返回累计处理长度；mask offset 是 `max(N−C+1,0)`，返回宽度依本轮分支为 `C+q−1`、`N+q` 或 C。[完整类](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L357-L479)

容器把 sliding/chunked 层都选为窗口型缓存，源码明确二者最后的差别还在 mask；混合模型不同层可保留不同跨度，配置中共享 KV 的层还可能不另建缓存。本轮不审计各模型具体的混合层模式，也不把普通“层数×统一长度”的算式无条件套到这些模型。

## 张量账与两种拓展策略

本文件里的普通 K/V 布局为 `[B,H,T,D]`，其中 H 是实际传给缓存的 K/V 头数；StaticLayer 从输入 K 的 shape 获取它。若每层 K/V 形状相同、均为独立存储且每元素 s 字节，则该层两张数组的逻辑元素载荷为 `2×B×H×T×D×s`；静态容量账把 T 换成 C。这是有条件的逻辑载荷公式，不是进程/GPU 峰值。实际模型若用 GQA/MQA，应另依据其投影与缓存调用确认 H，不能照搬 query 头数。本轮未读具体模型实现。

Offloading：已完整读官方策略文档和 Cache/CacheLayerMixin 的 prefetch、offload、update 路径。此版支持 DynamicCache/StaticCache 的 `offloading=True`，动态默认 `offload_only_non_sliding=False`、静态默认 True。代码包含异步预取下一层、当前层等待/更新/移回 CPU；官方“一次 GPU 只留一层”适合作为概念目标，不应写成任何时刻只有一层相关 GPU 分配的严格峰值定理。缓存数据仍要存储，CPU/GPU 传输也有成本；没有本轮速度或内存实测。[策略文档](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/kv_cache.md#L91-L152)；[调度实现](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/cache_utils.py#L713-L781)

QuantizedCache：仅完整读 `kv_cache.md` 的量化段落及示例，未读取 QuantizedLayer、QuantizedCache 或 HQQ/Quanto 实现。可据文档说明“降低 KV 表示精度以减少存储需求；短上下文可能不利于延迟”，不能给出精确压缩比、误差承诺、实测吞吐或已验证后端兼容性。该版文档列 HQQ int2/int4/int8、Quanto int2/int4，是版本化文档事实。[量化文档](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/kv_cache.md#L154-L196)

## 候选正文仍须守住的边界

- 未审计具体模型的 K/V 投影、RoPE、GQA 展开与最终 mask，因此模型级 shape/position_ids 结论需父级已有来源支撑。
- 未读取 quantization 代码、encoder-decoder cache 代码、旧别名包装类、FlashAttention/SDPA kernel 或编译内部；不能将文档支持表当作全部组合测试。
- 文档多轮/前缀复用示例已经读过，但未运行，亦未审计重编码后的严格 token 前缀一致性。不能把任何相似文本、改变参数/位置规则的请求都视作可安全共享缓存。
- 无模型输出、内存曲线、吞吐数字；源码分支推导与上游示例均不冒充实验。
