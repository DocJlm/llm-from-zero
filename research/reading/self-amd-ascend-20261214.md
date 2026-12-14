# 屏幕上都是 token/s，分母相同吗？

把图 978 的一份响应分开算两次。模型生成 300 个 token，eval_duration 是 7,999,162,966 纳秒，total_duration 是 8,143,598,687 纳秒。前者算出每秒 37.50 个，后者算出 36.84 个。两者都能从同一屏数据得到。

[Ollama 生成接口](https://docs.ollama.com/api/generate)把生成阶段的时间写在 eval_duration，单位是纳秒。图中脚本用了这一项，显示的正是 37.50。后一项包括生成以外的用时，仍是响应里的服务端字段。要知道用户实际等多久，还需在客户端记录发出和收到请求的时刻。对照[第十三编性能实验](../../docs/zh-cn/course/13-inference-deployment/benchmark.md)。

## 窗口左边和右边用了哪只钟

[AMD 平台资料](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models_amd)的两组模型目录中，八篇部署文档没有直接的 images 路径或图片标签。此次按文件位置看图，另对照相同用途的计时代码。图像和文档不是一一对应的运行记录。比如 gemma4 目录的 968、971、977、978、981 等图上出现的却是 Qwen3 8B。

| 图片行号 | 生成 token | 左侧显示秒数 | 除后截到小数点后两位 |
| --- | ---: | ---: | ---: |
| 969 | 512 | 16.866972899 | 30.35 |
| 970 | 512 | 15.875964223 | 32.25 |
| 971 | 512 | 17.185501537 | 29.79 |
| 972 | 512 | 15.919466305 | 32.16 |
| 973 | 512 | 15.621701663 | 32.77 |

五个结果都能按截断复算。第一行的原商约为 30.35518，若四舍五入会得到 30.36。Qwen3.5 目录的 vLLM 脚本在 curl 前后分别取时，按返回的 completion_tokens 除以时间差。右侧有的窗口显示服务内部一段时间内的吞吐，有的只显示设备状态。图 981 另取 predicted_ms，先除 1,000 换成秒。没有将这些读数混成同一配置的测速结果。

## 一份回包能证明几个模型运行过？

对照昇腾目录中 [Qwen3.6-35B-A3B](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models_ascend/qwen3.5/3.6/01-Qwen3.6-35B-A3B-vLLM-ascend%E9%83%A8%E7%BD%B2%E8%B0%83%E7%94%A8.md) 和 [Qwen3-8B](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models_ascend/qwen3/02-Qwen3-8B-vLLM-ascend%E9%83%A8%E7%BD%B2%E8%B0%83%E7%94%A8.md) 两篇。保留原始文件摘要，只在内存中把长型号替换为短型号，再比较文本。

- 从第 235 行开始的模型列表，两份只在 data 字段有差别，替换后逐字相同。
- 从第 283、358 行开始的两个响应，逐字段比对只差 model。替换后连标识、生成时间和文字都相同。用量都是 12 + 838 = 850 和 20 + 483 = 503。第 427 行展示的 Python 对象甚至无需替换，整行相同，均标为 Qwen3-8B。这里按重复示例记，不能作为两次独立推理的证据。
- [MindIE 材料](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models_ascend/qwen3)的旧笔记保留了对括号位置的疑问。本次完整抽出第 152 行开始的代码块，用 JSON 解析器读取成功。queue_wait_time 在 usage 内，decode_time_arr 在外层，两数组长度分别为 373 和 372。计数 20 + 373 = 393。此次只纠正可解析性的判断，未认定采样边界和时间单位。
- 同目录 SGLang 示例的启动命令和 curl 都写 30000，Python 客户端却写 3000。这里只核配置字符串，没有连接平台。

## 哪部分核对完了？

这是第 46 份补表。[逐图观察](self-amd-ascend-20261214.jsonl)共 28 个位置，979 与 988、980 与 989 两对文件分别相同，共 26 个对象。[核验清单](../manifests/self-amd-ascend-20261214.json)绑定 13 份对照文档。来源 self-llm 固定在 `e0fe14a35123f5cab6d32cb9e716b571bf0994cf`，仓库标注 Apache-2.0。运行 `python -B -X utf8 research/reading/self-amd-ascend-20261214.py` 需前批台账、固定语料及 Pillow。未下载权重、开通实例或运行上游服务。

self-llm 在媒体表中原来没有单项记录的 807 条路径现全部进入补表，按 Git 对象去重为 698 份。原表另有 72 条已读、2 条重复，151、152、398 三张存在遮挡的截图保留部分可读状态。媒体表以外另有 16 条原始未记项，含占位文件、许可、忽略配置和两份数据，见清单，未在这里增记为教程通读。跨项目补表累计 975 / 2,106 个路径，尚余 1,131 个。
