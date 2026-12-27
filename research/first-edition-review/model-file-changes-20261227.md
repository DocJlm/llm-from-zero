# 一份实现多了几千字节，书里的读法还适用吗

2026-12-27。沿[同一轮版本清单](model-source-links-20261227.md)继续看 22 个内容标识不同的文件位置。原来的 206 个完整提交号地址与 3 个标签地址中，还涉及目录、提交改变但所查内容相同、旧路径迁移等情形，不并入本表。文章输入固定为 `70004d141d22d5afbd18dac09e19d4d39f483061`，两端文件各按[版本记录](model-artifacts-20261227.json)中已取得的具体提交号再次读取。默认分支之后仍可变化。

## 先排除两种误读

[比较程序](model-file-changes-20261227.py)取回两组各 22 个文件，共 1,767,525 字节，逐一核路径、大小与 Git 文件对象号。只在内存中解析，未导入上游源码或获取权重。覆盖 19 篇专题，21 对 Python 文件与一对文档。下面的代码位置从 Git 文件第一行起算。[逐项回执](model-file-changes-20261227.json)记录两端版本、文件 SHA-256、文章 SHA-256、函数相对变化和同名单词出现的行号。

第一种误读是把文件变化当成读者要找的语句也变了。以 MiniMax Music 3 接口文档为例，对照[原第 34 行及第 73 行](https://github.com/huggingface/diffusers/blob/d035dcd7cc7c88e0a154609b62887d50bba9fdc2/docs/source/en/api/pipelines/minimax_music3.md#L34-L73)和[另一版同一区间](https://github.com/huggingface/diffusers/blob/0fe91f0368fa636e43701120873fd4270a2e0915/docs/source/en/api/pipelines/minimax_music3.md#L34-L73)，两条设备设置语句后各多一段注释。两次改动只加注释，不能从设备名推导出每种设备已实跑，或推断实现目录里其他文件的变化。

第二种误读是把同一个单词当成同一个调用。Gemma 3n 教材第 236 行的 forward 匹配到 23 个不同的同名方法。该段讨论文本注意力和共享缓存，应沿文本注意力类核对。Gemma 4 的 decode 在讨论推理时延，语音专题里的 session 来自一个网址。这两个位置都不能证明正文调用了对应方法。

## 逐处回查

| 专题 | 核对的位置 | 对教材的影响 |
| --- | --- | --- |
| [OLMo 3](../../docs/zh-cn/models/olmo-3.md) | [旧版构造器](https://github.com/allenai/OLMo-core/blob/0589a034f721f13383d4c1a519df9e6880691212/src/olmo_core/nn/transformer/config.py#L1647-L1769)与[后续构造器](https://github.com/allenai/OLMo-core/blob/adeccd3654097d6b8541f65fce5de53b68551c95/src/olmo_core/nn/transformer/config.py#L1687-L1810) | 核对 llama_like 的变更段落。启用融合且未指定 KV 头数量的路径改选 fused_v2，还处理了后端默认值。函数参数表相同不能保证内部选择相同。原专题注明了读的版本，不外推后端。 |
| [Gemma 4](../../docs/zh-cn/models/gemma-4.md) | [旧版 400–419 行](https://github.com/google-deepmind/gemma/blob/0513283af5afffa27390b6ede2facc35d0f16e08/gemma/gm/nn/gemma4/_modules.py#L400-L419)与[后续 405–424 行](https://github.com/google-deepmind/gemma/blob/5249d3f75a803586b8a8a676065ac8d4c5ccd53b/gemma/gm/nn/gemma4/_modules.py#L405-L424) | 这个初始化方法里 K、V 都按传入的 cache_size 分配，两个版本的该方法语法树一致。判断每层实际传入的长度还得看外围调用，不能从这个方法单独确定整机显存。 |
| [SmolLM3](../../docs/zh-cn/models/smollm.md) | [旧版](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/models/smollm3/modeling_smollm3.py#L56-L183)与[后续版本](https://github.com/huggingface/transformers/blob/f49b28caecaa62d8ada68f639d06aad8b2aea7b6/src/transformers/models/smollm3/modeling_smollm3.py#L103-L226) | 旋转位置函数删去了未使用的 position_ids 形参。两处实际调用都只给了前四项。更新缓存仍在调用注意力接口之前，显式扩展 KV 则在 eager 实现中。只对这条路径作静态判断。 |
| [Gemma 3n](../../docs/zh-cn/models/gemma-3n.md) | [旧版 1212–1271 行](https://github.com/huggingface/transformers/blob/c587bc884db2c2e31fc2b8102314656b17aa07b1/src/transformers/models/gemma3n/modeling_gemma3n.py#L1212-L1271)与[后续 1190–1246 行](https://github.com/huggingface/transformers/blob/f49b28caecaa62d8ada68f639d06aad8b2aea7b6/src/transformers/models/gemma3n/modeling_gemma3n.py#L1190-L1246) | 两处都保留给共享层取用的键值。旧版用层编号索引，后续代码用层类型索引。跟读旧版时要保留来源提交。这里未核完新版本的外部配置或全部缓存后端。 |

## 数字的分母

只遍历文件顶层和类体直接声明的同步、异步函数，按类名与函数名分组。重载的多个定义在同一个组中按出现顺序比较。跨版本合并后共 746 个位置。344 个位置的定义语法树相同，173 个位置的参数树有差别，103 个位置有其他差异，65 个位置只在后续版本出现，61 个位置只在原版本出现。参数树包括默认值与类型标注。后续缺少某个名字也可能是改名、移入别的模块或改由继承提供。没有逐项通读 746 组函数，更没有执行它们。这里只按上述问题静态回看了若干段落。
