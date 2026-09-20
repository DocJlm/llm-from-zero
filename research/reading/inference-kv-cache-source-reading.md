# 13.03 KV 缓存来源阅读范围

2026-09-21；固定 Transformers `v4.57.6` / `753d61104116eefc8ffc977327b441ee0c8d599f`。本记录是实际逐行显示并阅读的范围，不是下载清单的替代标签。

## 排重与版本继承

先检索 `.references/` 的 `cache_explanation`、`kv_cache`、`cache_utils` 以及 13.01 记录。此前未发现两个目标文档的固定版本缓存；发现 `.references/google-primary/gemma3n/huggingface/transformers/cache_utils.py`，但其 manifest 为提交 `c587bc884db2c2e31fc2b8102314656b17aa07b1`，105,927 bytes，SHA-256 `5f02aa6a1ed561116ea755c8d4615709cf2813ef11cc34ad919f8d58cd0ead0c`，与本轮不同。

查阅 `research/manifests/gemma3n-code.json` 对应条目及 `research/reading/gemma3n-reading.jsonl` 的 cache_utils 一条记录：旧阅读为 114–332、1711–1930，观察包括共享层、W−1 尾部及 prefill full states。此处只做去重/版本对照，没有冒称重新通读 Gemma3n 研究。13.01 的 `inference-request-lifecycle-sources.json` 开头继承固定提交；不重做 tag-to-commit 核验。三个本轮目标文件从该 commit 的官方 raw URL 单独获取，没有拉取整个仓库。

## 实际阅读

| 来源缓存 | 一基闭区间 | 状态及具体观察 |
|---|---|---|
| `.references/inference-kv-cache/cache_explanation.md` | 1–186 | 全文文字、公式与代码块完整读；旧状态因果稳定、每层缓存、mask 覆盖过去加当前、cache_position 计入 padding 位置、legacy 格式与转换示例。未执行示例、未跟随全部链接。 |
| `.references/inference-kv-cache/kv_cache.md` | 1–277 | 全文文字与代码块完整读；dynamic/static 的窗口例外、offloading 传输权衡、量化仅文档层证据、encoder-decoder/Mamba 的适用边界、多轮及前缀缓存示例。一次合并工具输出开头被截断，已独立补读 1–35，才将全文标已读。 |
| `.references/inference-kv-cache/cache_utils.py` | 1–481 | imports；完整 CacheLayerMixin 26–81、DynamicLayer 84–164、DynamicSlidingWindowLayer 167–245、StaticLayer 248–354、StaticSlidingWindowLayer 357–479；空张量/延迟分配、cat 重绑、静态 index_copy、长度/offset 分支、窗口累计长度均逐段核对。 |
| 同上 | 666–1109 | 完整 Cache 666–907、DynamicCache 910–1028、StaticCache 1031–1107；层对象创建、early_initialization、委派尺寸、offload 调度、layer_types 分派与共享层截取。类方法、property、示例说明均读，不只签名。 |

两个文档合计 463 行全文文字；代码实际已读 925 行。上游代码共 1,493 行，**未通读全文件**。曾全文件检索 class/def 名称仅用于导航，不能把命中行之外的实现登记为已读。窗口类与类基类是本轮直接必要依赖，不扩展整库审计。

## 未读与未执行

`cache_utils.py` 482–665（量化层与后端）、1110–1493（QuantizedCache、EncoderDecoderCache、旧别名/特例等）没有逐段阅读；导航命中不算已读。没有下载/读取模型 forward、mask 构造器、具体 attention kernel、量化依赖或编译实现。

活动计数：torch/Transformers imports 0，模型加载 0，模型 forward 0，采样 0，训练/旧 Lab 0，基准测试 0，安装 0。仅文本/哈希/JSON 检查。三个来源保留上游原字节；不提交 `.references`。
