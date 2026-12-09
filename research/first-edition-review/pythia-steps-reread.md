# 同一个训练终点，为什么会出现两种文件大小

复核日期为 2026-12-09。范围是 [Pythia](../../docs/zh-cn/models/pythia.md)、[论文带读](../../docs/zh-cn/papers/pythia.md)、[参数计数](../../docs/zh-cn/labs/count-model-parameters.md)与[检查点实验](../../docs/zh-cn/labs/checkpoint-observer.md)的相应段落。保留原论文与后续论文的既有阅读日期。这轮没有重读全部论文、训练模型、复现原作者的全套评测或审完全部上游代码。

## 先从分支查到文件

[官方模型卡](https://huggingface.co/EleutherAI/pythia-70m)的用途和训练段落说明了 154 个检查点以及最终分支的对应关系。[原始论文](https://arxiv.org/abs/2304.01373v2)本轮核对摘要，模型系列的历史范围沿用前次[逐页记录](../reading/pythia-primary-notes.md)。[官方代码仓库](https://github.com/EleutherAI/pythia)查检查点说明。没有把一个 70M 仓库的当前分支数量推广到全部家族。

实查 [70M 的分支接口](https://huggingface.co/api/models/EleutherAI/pythia-70m/refs)，所有分支名恰为 154 个预期 step 和 main。取四个相应提交的文件清单，按各自的 LFS SHA-256 与长度核对本地文件。三份 checkpoint 使用已有缓存，另取得主分支当时指向的固定提交的 safetensors。配置和分词器 JSON 在两个终点提交中的 Git blob 分别相同。主分支的元数据标记 Apache-2.0，三个 step 的接口没有返回许可标签。未从该标签推断其他材料许可，不将权重、网页、论文、源码快照或训练数据收入读者包。详细 URI、时间与文件摘要在[逐张量结果](./pythia-steps-weights.json)。

## 文件头和平台汇总的差额

- [格式说明](https://github.com/safetensors/safetensors#format)核对开头的 8 字节长度、数据偏移和零维标量。[历史实现](https://github.com/huggingface/transformers/blob/v4.24.0/src/transformers/models/gpt_neox/modeling_gpt_neox.py)第 87、93、246 行核对三个缓冲区。原本的阅读笔记与单测只解释了平台数字，没把六个形状为空列表的张量算进去。本次修正并保留旧读范围。
- 逐个解析旧存档头与本次完整文件的头，两份 JSON 相等。a39f36b1 的 94 个张量含 76 个与 de3e4e2d 共有的参数张量，另外 18 个按六层各三种分组。每个掩码与下三角全 1、上三角全 0 的 U8 张量相等。6 个标量占用 12 字节。平台汇总为 95,592,496，实际总数为 95,592,502。各提交的接口摘要也不能代替对应物理文件的头部。
- 通过本地 [storage.py](../../labs/02-model-budget/storage.py) 各运行一次默认算账、主分支固定文件、step143000 文件。每个文件的数据区间连续，各张量按类型、形状计算的字节数与区间相等，最后一个偏移量加上文件头与实际文件长度相同。独立的张量读取程序用 FP32 比较全部 70,426,624 个共有元素，逐元素数值相等。这里未声称所有字节相等，也没有将两个提交分别在不同软件栈下跑推理来比较。

## 读者包与得分

[重建记录](../starter-downloads-v1/replay.json)对应 21 个文件，包含新脚本和修正后的单测。标准库入门脚本及本轮打包回归共检查计数 5 项、计分 3 项、练习审核 10 项。该回归运行库为 PyTorch 2.9.1 与 Transformers 4.57.3。之前 starter-downloads-v1 的下载截图、首次权重重放和另一套环境记录留作历史材料，不能拿来证明新包。

实际模型重放使用 Python 3.12.10、PyTorch 2.8.0+cpu、Transformers 4.57.6、两线程 FP32 和 eager attention，环境禁止联网。分别运行工作区脚本和新 ZIP 解压所得脚本，各跑 3 个检查点、每次 6 句，均只在本地使用固定缓存。两个完整 JSON 与 CPU 参考记录除创建时间外逐字段相同，包括续写 token、损失和加载信息。[核对结果](./pythia-steps-audit.json)存两次重放摘要、输入文件对应关系、中文三句的损失拆分和按句与按位置的两种平均值。未增加样本，不推断中文与英语相对能力。

原论文表 12 的数值沿用既有逐页记录。这次在已存档的对应评测 JSON 中只检查 results.arc_easy 四个字段，按 Git blob 与 SHA-256 双重核实。两种标准误均舍入为 0.010。现有材料不足以定位 0.001 的形成原因。

## 复查入口

从项目根目录运行。原始数据留在 .references 内，下面的研究核查依赖这些本地缓存。初学读者只需解压入门包运行 storage.py 即可复算示例。

1. 用本轮环境运行 [张量比对](./pythia-steps-weights.py)。它核对冻结的元数据和 LFS 摘要，不从可变分支替换权重。运行 [打包脚本](../starter-downloads-v1/reader.py) 时使用 Git 已跟踪的四个实验和两份许可文件。
2. 运行 observe.py，加上 `--offline --cache-dir .references/starter-pythia-replay/hub --output .references/pythia-steps-20261209/replay.json`。输出已存在时请保留原值，使用独立复核目录。第二次由 [check-checkpoints.py](../starter-downloads-v1/check-checkpoints.py) 接收解释器、缓存、ZIP 和本轮 bundle 输出目录。
3. [交叉核对](./pythia-steps-audit.py)使用上述两份结果和研究快照。[第一编复算](./pythia-steps-part01.json)沿用 part01-check.py 的判断，仅改结果输出文件名。覆盖 180 篇主线课程次序、48 次命令行的 240 个状态及 8 条分词示例。

## 首次构建与读者路径

[96694389e 构建](./pythia-steps-build.json)和 [545 项测试](./pythia-steps-test.json)通过，[资料清单](./pythia-steps-panels.json)检查时已有另一笔只涉及译文核查的提交。[四页跳转和下载](./pythia-steps-reader.json)在 320 深色、360 浅色、1280 浅色下完成，含跨页锚点、展开来源、表格可到达最右侧、下载后逐文件比对、实际运行计数与单参数脚本。查看九张截图，发现宽屏表格把 −12.6496 的末位折到下一行，需增加逐格完整显示检查。此轮保留为调整前证据。[站内入口](./pythia-steps-links.json)检查 11,952 个正文内部链接，包括 9,248 个带片段的入口。搜索覆盖全部 505 页，公式 19,975 处。第一次全包检查尚在下载时关闭了预览，产生连接重置。重启相同构建的本地预览后，重跑全部 146 个 ZIP、677 个相对引用通过，无缺失。读取的是本地构建，未访问公开部署。
