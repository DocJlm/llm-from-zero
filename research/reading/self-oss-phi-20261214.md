# 从 4,456,448 个参数反查命中了哪两层

[Phi-3 配套 Notebook](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/phi-3)打印了 4,456,448 个可训练参数。看配置似乎应该改七种投影。实际把模型包起来以后，32 个块每块只找到两处。

## 用同一张名单检查两种结构

把 Phi-3 第 16 号单元和 [MiniCPM5](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/minicpm5) 第 17 号单元的配置解析出来，目标名、秩 8、alpha 32 和 dropout 0.1 一致。这里的单元按文件顺序从零起数。先核对固定索引和 Transformers 内置类的全部状态键，再在 meta 设备上用 PEFT 注入，逐块检查增量矩阵与原矩阵的形状。

| 固定模型 | 状态键数量 | 实际命中 | 可训练元素 |
| --- | ---: | --- | ---: |
| [Phi-3 mini](https://huggingface.co/microsoft/Phi-3-mini-4k-instruct/blob/f39ac1d28e925b323eae81227eaba4464caced4e/model.safetensors.index.json) | 195 | o_proj、down_proj 各 32 层 | 4,456,448 |
| [MiniCPM5 1B](https://huggingface.co/openbmb/MiniCPM5-1B/blob/ac83f813ba7da263c51a9f3ec37c2072597e54af/model.safetensors.index.json) | 219 | 七项各 24 层 | 5,603,328 |

在 Phi-3 中，Q、K、V 收在 qkv_proj，前馈的两个上行分支收在 gate_up_proj。短名 v_proj 与 qkv_proj 末尾有几个相同字母，完整的模块名仍不匹配。留下的两块对应 32 × 8 × [(3,072 + 3,072) + (8,192 + 3,072)]。再加底座得到 3,825,536,000，两项都与保存的打印结果相同。这个对照用了固定版本的内置模型类，未执行笔记本加载的远程实现。可与[上批 Yi 的六类命中](self-spatial-yi-20261214.md)一起检查。

另一个容易漏掉的尺寸在 [MiniCPM5 配置](https://huggingface.co/openbmb/MiniCPM5-1B/blob/ac83f813ba7da263c51a9f3ec37c2072597e54af/config.json)。每头宽 128，16 个查询头共 2,048，残差通道宽 1,536。沿着真实形状读，Q 对应的 A 是 8 × 1,536，B 是 2,048 × 8。K、V 分别只有两个头，各自输出 256。

## 同一组头数还能解释两张缓存截图

按每元素两字节、24 层、K 和 V 都存，单个位置占 2 × 24 × 2 × 128 × 2 = 24,576 字节。这里只计算[键值缓存](../../docs/zh-cn/course/13-inference-deployment/kv-cache.md)中张量的有效载荷。

- 图 935 的 504,192 个位置对应 11.5400 GiB，与画面 11.54 GiB 一致。命令给单个请求设的长度是 4,096。一个是池容量，一个是请求上限。
- 图 937 的 251,788 个位置按 K、V 分开算，每边 3,093,970,944 字节。二进制单位下约 2.88 GiB，十进制单位下约 3.09 GB。原图标了 2.88 GB，数值与二进制换算相合。未由此推定所有版本日志的单位约定。

## 专家投影在索引里为何找不到同名项

[gpt-oss 第 04 篇](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/gpt-oss)的第一个配置列出 7、15、23 号块的两类专家参数。与[固定文件索引](https://huggingface.co/openai/gpt-oss-20b/blob/6cee5e81ee83917806bbde320786a8fb61efebee/model.safetensors.index.json)逐项比较，磁盘侧独有的是 96 个 blocks 和 scales 键，内置结构独有的是 48 个未拆分投影键。其余键对应。不能把 459 和 411 的差值直接当成缺失权重的数量。

按原配置在未量化的结构上检查，96 个普通投影贡献 3,981,312 个元素，六个专家参数贡献 11,059,200 个。分别检查增量与原投影的形状，专家侧得到 32 × 2,880 × 5,760 及 32 × 2,880 × 2,880。**PEFT 对 GptOssExperts 发出了层类型不受支持的警告**。只核到结构和形状，没验证权重读取、量化算子、前向、反向或合并正确性。参阅[模型专题](../../docs/zh-cn/models/gpt-oss.md)。

## 真的把两条样本放在一起

从同篇第 167–176 行取出整理批次的类，接上固定版本的 default_data_collator。人工准备长度 3 和 2 的两条序列，直接堆叠抛出 ValueError。手动把第二条补成 [7, 8, 0]，注意力掩码设为 [1, 1, 0]，这次能组成批次，克隆出的标签却仍是 [7, 8, 0]。只有明确把补齐位置换成 −100 后，标签才是 [7, 8, −100]。这一步只处理补齐，哪些对话角色参与监督还要按[标签边界](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md)决定。没有执行其他训练段落。

Phi-3 的另一处对照来自图 938。放大请求体能读到 hisroty。单独取服务第 100–106 行，分别省略历史、传入截图的拼写、传入空的 history、送入含问答的 history，四次给模板的消息都只有当前一问。更正键名仍不足以恢复历史，还需要把历史内容加入消息列表。

## 范围

[22 个图像逐项记录](self-oss-phi-20261214.jsonl)对照 10 份材料，来源 self-llm 固定提交 `e0fe14a35123f5cab6d32cb9e716b571bf0994cf`，仓库标注 Apache-2.0。三份模型卡分别标注 MIT、Apache-2.0 和 Apache-2.0。只保留原创笔记、断言与[清单摘要](../manifests/self-oss-phi-20261214.json)。未下载权重或运行外部服务。

复核使用 PyTorch 2.9.1+cpu、Transformers 4.57.3、前批固定的 PEFT 0.17.1 wheel 和 Pillow。模型 API 元数据 head.json、配置、权重索引及清单所列许可文件放在 `.references/self-oss-phi-20261214` 下对应的模型短名目录。固定语料与上一批台账齐备后执行 `python -B -X utf8 research/reading/self-oss-phi-20261214.py`。
