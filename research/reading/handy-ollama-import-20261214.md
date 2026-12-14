# 文件名字写着 instruct，能证明它做过指令训练吗？

[handy-ollama 自定义导入](https://github.com/datawhalechina/handy-ollama/tree/8993b28f69a48541bf22d09dda4169fb409294aa/docs/C3)第 159、191 行选的是 Qwen/Qwen1.5-0.5B。图 1039 的快照版本也能与这个仓库对应。到第 225 行，输出文件名已经含有 instruct。第 250 行又将模型量化。哪一步改变了训练方式？

先看证据能走多远。下载选择来源，转换改动表示和元数据，量化改变数字表示。另一个例子还给已有模型配了新系统消息。这里没有提供指令数据、优化步骤或由这些步骤产生的权重记录，不能从输出名倒推训练历史。

## 同样大的两个文件

取[底座版](https://huggingface.co/Qwen/Qwen1.5-0.5B/tree/8f445e3628f3500ee69f24e1303c9f10f5342a39)和[聊天版](https://huggingface.co/Qwen/Qwen1.5-0.5B-Chat/tree/4d14e384a4b037942bb3f3016665157c8bcb70ea)。按照 [Safetensors 格式](https://github.com/huggingface/safetensors#format)，前八字节给出小端序头长，张量偏移从后面的数据区起算。两个文件的前八字节和 32,992 字节头部完全相同。各有 291 个张量，每项起止之差都等于各维相乘再乘两个字节。逐项排序后没有间隙，得到 33,000 + 619,570,176 × 2 = 1,239,173,352 字节。

如何分辨它们？每个文件各取三个位置的前 4,096 字节。以下偏移从文件开头的零开始计数，表中只列 SHA-256 前十二位。

| 位置 | 起始字节 | 底座版 | 聊天版 |
| --- | ---: | --- | --- |
| 输出头 | 33,000 | 701966e6f2a4 | 331de25b45b2 |
| 输入嵌入 | 311,197,928 | 701966e6f2a4 | 331de25b45b2 |
| 第零层 Q 投影 | 643,866,856 | db48c3d0471c | 02be666e8eb6 |

同一行两个版本的抽样内容不同，足以排除两文件逐字节相同。每列前两行抽样相同，只能说明检查的窗口相同，不能用来证明整张表相等或两个参数对象绑定。文件总摘要来自仓库 LFS 元数据，本次没有下载完整权重重算。

## 同一个模型，两个参数数目

在 PyTorch 2.9.1+cpu 的 meta 设备上分别用两个配置创建 Transformers 4.57.3 的 Qwen2ForCausalLM。291 个状态键和各自形状都与文件头一致。输入嵌入和输出头在文件中各有独立区间，创建模型后程序却能直接验证两者的 weight 是同一个对象。按状态名求和为 619,570,176，按独立参数为 463,987,712。相差的 155,582,464 正好是 151,936 行、每行 1,024 个数。见[第 503 课](../../docs/zh-cn/course/05-text-language/embedding.md)。

逐项对照 config.json 只有 eos_token_id 不同，依次为 151643 与 151645。两份生成配置还在是否采样和终止编号上有区别。分别渲染一条相同的用户消息，两套默认系统消息只差句号。给出显式系统消息后，两个测试串相同。这些均为结构、字节和模板对照，未比较回答质量。

## 使用教程前还要分清哪些证据

- 图 1044 有 291 个张量、16 个查询头、16 个键值头和 151643 的结束号，均与底座版本相符。图 1045 列出 407 MB 的量化条目，图 1046 的文件页却写约 1.25 GB，无法只凭名字把它们当同一件产物。文中另一处目录树第 30 行写 Qwen，引用第 52 行写 Qwen2。截图中的量化命令只作历史记录，使用前另查[官方导入说明](https://docs.ollama.com/import)。
- 图 1048 的安装程序路径和 1049 的模型目录变量作用不同。1051 和 1053 两处 blobs 都出现五个一样的短前缀。要判断模型是否可用，还要定位清单，不能仅凭文件夹大小。
- 图 1054 给出 OLLAMA_GPU_LAYER，图 1056 显示一次 GPU 分配。在[上批三个版本](handy-ollama-host-20261214.md)的 envconfig/config.go 中都能找到 OLLAMA_MODELS 和 CUDA_VISIBLE_DEVICES，均未找到前一个开关。检查范围限于这三个文件，未将该变量与 GPU 状态建立因果关系。[官方硬件说明](https://docs.ollama.com/gpu)另述设备可见性。对第 3 篇的 Linux 脚本仅用 Bash 语法检查，解析在脚本第 5 行即正文第 75 行失败，未执行服务操作。
- 上游图 1042 带有疑似访问凭据，不应作为读者配图。未转录、尝试或验证该值，未操作账户。

## 复核范围

Datawhale 固定版本 `8993b28f69a48541bf22d09dda4169fb409294aa`，许可 CC BY-NC-SA 4.0。两份 Qwen 仓库的 LICENSE 为 Tongyi Qianwen Research License Agreement。仅保留[原创的 23 条观察](handy-ollama-import-20261214.jsonl)和[核验摘要](../manifests/handy-ollama-import-20261214.json)。本次未运行转换、量化、模型前向或 GPU 工作负载。

在上批固定语料、三版 Go 源文件、Pillow、Jinja2、Git Bash 及前述 CPU 包就绪后，运行 `python -B -X utf8 research/reading/handy-ollama-import-20261214.py`。模型资料放在 `.references/handy-ollama-import-20261214` 下同名模型目录，含 API 元数据 head.json 和清单中的五个原文件。对各 model.safetensors 的首个范围请求为 0–65,535，仅保留前 33,000 字节为 header.bin。另按表格顺序取三处各 4,096 字节，存成 window-0.bin 至 window-2.bin。八次请求均核对 206 和 Content-Range，复核时用固定摘要检查本地字节。
