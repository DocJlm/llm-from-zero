# 早期截图怎样对回实际课文

2026-12-13。固定 [self-llm](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf) 与 [hello-agents](https://github.com/datawhalechina/hello-agents/tree/b4aca1af44b7a492b4bfdec5aa100d556c65db54)。原清单许可字段分别为 [Apache-2.0](../manifests/datawhalechina--self-llm.json) 和 [NOASSERTION](../manifests/datawhalechina--hello-agents.json)，未据此断定第三方截图可再分发。原件留在本地。

## 此次补的是哪一列

[旧系统资料清单](systems-corpus-media-audit.jsonl)列出 2,579 个媒体路径，其中 473 项已有逐项记录，包含 12 项局部查看。第 219 批的上下文汇总只包括 380 项。第 220 批另有 [15 份阅读笔记](systems-batch220-rag-retrieval-tables-and-inputs.jsonl)和[各自的上下文](systems-media-context-batch220.jsonl)，已在原始总表里，这次补入汇总。余下 78 项早在第 33 至 51 批和第 136 批看过或对过重复，正文对应关系此前没有放进同一张表。

[第 221 批逐项记录](systems-media-context-batch221.jsonl)每行指回原始阅读文件和行号。核了 473 个路径的原件、长度、Git 对象号及 SHA-256。对 78 项另读原笔记要点、各个引用行和局部旁文，回查引用者的提交与文件摘要。旧记录给出的范围仍保留，原来 72 项标作全文、3 项局部、2 项重复、1 项辅助。这里的全文沿用旧表的可见图像标记，不能增加独立文章篇数。

- 32 份文件里与图名相关的 81 行，包含 76 处 Markdown 图片、2 处 HTML 图片、1 处大小写差异、1 行注释和 1 行目录树。Markdown 形式包括 Notebook 第 12 格（从零编号）第 3 行。它与对应教程第 381 行用同一幅训练进度图，不能算作两次训练。
- 这次直接回看 9 幅图的可见画面。另 3 个路径逐字节对回这 9 幅中的三个原件，其余 66 个路径沿用原视觉范围。两幅百川配置的第 20 行、第 192 行仍有红框遮挡。端口映射图能看到服务弹窗，弹窗后被盖住的实例信息不补写。没有连接任何实例。
- 全表保留具体来源，不按文件扩展名判断是否有教学价值。旧状态中 RAG 图和 SGLang 动画的补看分别见[三张 SVG](rag-svg-20261213.md)和[原 GIF](sglang-routes-20261213.md)，不倒改当时的查看方式。没有运行上游训练或服务，没有把界面读数记成本书实测。

## 三组重复给出的教训

### 进程在回答谁的问题

[8B 部署课](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models_ascend/qwen3/02-Qwen3-8B-vLLM-ascend部署调用.md#L225)与 [35B-A3B 部署课](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models_ascend/qwen3.5/3.6/01-Qwen3.6-35B-A3B-vLLM-ascend部署调用.md#L225)第 1、60 行写入不同型号。两文第 225 行的启动图却逐字节相同，第 432 行的吞吐图也逐字节相同。能认出相同进程号和时刻，画面没有独立锁定所载权重的标识。即使能对到一个模型的名字，也不能由此产生两份独立成绩。

旧注记说单请求活跃时的吞吐多在 21.1 至 30.1 token/s。重新逐行看，运行数为 1 时还有 4.0 的一行。运行数已经为 0 的行也可见 3.6、24.5、25.1。用某一刻的运行数筛选日志会丢掉部分非零读数。给学习者做时间线时应分开记区间生成量、区间长度和采样时仍在运行的请求数。见[请求调度](../../docs/zh-cn/course/13-inference-deployment/serving-schedule.md)与[服务测量](../../docs/zh-cn/course/13-inference-deployment/benchmark.md)。

### 三个文件能否拼成一次公式识别

[MiniCPM 课](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/MiniCPM-o/04-MiniCPM-0-2.6%20Lora微调.md#L509-L542)第 513 行的输入和 [Qwen2-VL 课](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Qwen2-VL/06-Qwen2-VL-2B-Instruct%20Lora%20微调案例%20-%20LaTexOCR.md#L596-L619)第 600 行的输入是同一个 400 × 50 文件。两者图末都有两个 F。再对回第一篇第 535 行，微调后的回答却是带 Φ 的三个分量，第 542 行的截图仍渲染成前面的双 F 公式。能确认三项不一致，不能确定哪一步引入错位。

另一例可把错误缩小到一个字母。第二篇第 608 行输入图开头读作 `trires`，第 612 行的输出文字和第 619 行的渲染结果都是 `tries`。即使渲染图和输出文字相符，输入和输出仍差了一个 r。验收时应让样本编号、输入内容摘要、模型原始返回和交给排版程序的文字能逐项对应。公式编辑器横向窗口外的字符仍保留未知。

### 正文出现一次，页面显示几次

[Qwen1.5 教程](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Qwen1.5/07-Qwen1.5-7B-Chat%20vLLM%20推理部署调用.md#L131)第 131 行把文件名中的 `vllm` 写作 `vLLM`。固定树里有忽略大小写后相符的原图。单列这一处，不能只在不区分大小写的磁盘上检查路径。没有断言上游网站现在返回何种状态。

MLX 说明第 80 行是注释，图在第 90 行才实际引用。几何证明说明第 9 行是示意图，第 50 行仅列文件树。只数文件名出现次数会各多算一次。

## 下一轮如何取原件

[分组索引](systems-media-map-20261213.json)中的行号从 1 起算，指向原始媒体清单，按完整文件 Git 对象号分组。473 条有记录的路径对应 454 种文件内容。旧表余下 2,106 条中，2,094 条为图像，12 条为音视频。九条与已有记录的对象号和大小相同，包括英文 RAG 图、两张标识和不同课程引用的示例。仍须看各自的引用语境，索引没有将它们自动改成已读。

其余 2,097 条分成 1,786 组。其中 1,220 组至少有一项被旧表识别为独立课文引用，共 1,486 个路径，包含组内其他副本。另 566 组共 611 项，还要分别核 Notebook、变体、配套材料或未找到引用的原因。优先处理 `article` 中的第一个路径，再逐一比对同组引用。相同图像可以复用视觉判断，各篇中的含义仍要分开记录。该分母只反映这份固定系统清单，其他专题另行留存的补查结论仍要逐条合并。

## 复查与失败条件

在第 221 批资料版本、相同本地快照和完整 Git 历史下，从仓库根目录用启用断言的 Python 3.13 运行。第一个步骤写出第 221 批和分组表，要求原始媒体表的整个摘要匹配。第二个步骤刷新覆盖表。最后一步对比第 219 批的汇总与本次结果。日后新增批次时应从本批提交另取检查输入，避免把后续结果混入历史复查。

```powershell
python -B -X utf8 research/reading/systems-media-map-20261213.py
python -B -X utf8 research/reading/systems-media-context-refresh.py
python -B -X utf8 research/reading/systems-media-check-20261213.py
```

[分组及逐行对应](systems-media-map-20261213.py)、[刷新程序](systems-media-context-refresh.py)、[回归检查](systems-media-check-20261213.py)均实际运行。[覆盖表](systems-media-context-coverage.jsonl)原 380 项上下文未变，新增 15 加 78 项。[分类汇总](systems-media-context-summary.json)保留未完状态。临时目录里先生成一份正常结果，再分别注入重复上下文、重复媒体、错误提交、错误摘要、空证据、找不到原路径和总数不一致，七次都在写表前拒绝，前次输出逐字节未变。
