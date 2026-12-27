# 一个检查点包里有多少个模型可选

[核对程序](../../scripts/index-tensor-files.py)读取[现用清单](../../docs/public/labs/archive-checksums.txt)的 200 份下载，先比对完整 ZIP 摘要，再在内存里逐级读成员，不执行下载包里的代码。外层 65,835 个文件位置。打开 8 份内层 ZIP、3 个 wheel 和 1 个 tar.gz，另见 612 处。单独压缩的 JSONL 没有按文件夹展开。

## 先确定统计范围

[机器记录](tensor-files-20261227.json)里的四种后缀共有 3,247 处，分布在 36 个外层包，跨包按完整内容摘要合并得 3,177 份。3,133 个 PT 有序列化目录及数据条目，20 份 QPACK 有清单与编码文件。没有执行 pickle。93 份 BIN 包括源码包里测试网络响应的 n35-response.bin，文件名不能证明用途。另有一份 safetensors。检查范围不含 1,714 份 NPZ、7,410 份 NPY，也不涵盖所有可能的权重表示。

逐个成员按清单及包内遍历顺序累计摘要，记录包路径、含内层路径的文件名、长度和 SHA-256。对照作者提交 d253f41e9 的 labs 与 research，两棵目录有 281 个不同的 Git 对象匹配 351 个文件位置。通过 Git 对象接口读回原字节，按长度和 SHA-256 复核。一个对象可能对应多个文件名。内容匹配本身不能证明作者、上游训练数据或分发许可。

## 另外两个包怎样核对

- [十个训练进度](../../docs/zh-cn/labs/unified-multimodal.md#ten-validation-steps)从第 200 步到第 2,000 步。十份检查点都和各自的摘要文件、验证取样记录对应。十份预测表逐份核摘要，6,720 行按每步 384 条问答和三组各 96 条图像任务核对。检查 2,880 个原始输出路径和摘要，要求每个都被一条预测引用且没有漏项。[历史选点](selection-steps.md)另存训练与验证背景。
- [取件卡](../../docs/zh-cn/labs/answer-windows.md)按 center 与 rotate 和种子 11、29、47 组成六个目录。逐份核对 run.json 的条件、种子、final.pt 摘要。[训练记录](answer-windows.md)保留原有范围。这两组文件在上述目录中没有同字节的独立对象，不能据此推断缺失。

## 两份内容相同的存档

[配套检查](tensor-files-20261227-fixture.py)在临时目录执行[读者练习](../../docs/zh-cn/labs/capability-project.md#missing-marker)。先让实际读取函数处理缺收据的文件，再让它处理连同收据一起改过名的副本。前者找不到文件，后者遇到身份不符。两者都没到加载入口。原件对照走到入口，测试在这里截停。这次没有重放训练。

[原始测试](../../labs/122-capability-project/test_public_pipeline_v1.py)使用随机初始化的小模型验证保存和读取。另用相同构造函数和种子 1708002 在 CPU 离线生成，22,720 个参数，序列化后与包内 93,296 字节完全相同。这只能复现流程用的小模型。公开预训练模型的研究仍须单独审查。

~~~text
python -B -X utf8 scripts/index-tensor-files.py --compare-tree d253f41e982d40256a4164701268b4c10d6ab87d
python -B -X utf8 research/first-edition-review/tensor-files-20261227-fixture.py
~~~

从完整检出根目录运行。第一条默认复核[网页索引](../../docs/.vitepress/tensor-files.json)，显式传入的作者提交需要本地已有对应历史。去掉历史对照选项只复核现用包。第二条使用机器记录中的库版本和 Python 3.13。两条输出分别对应机器记录中的 inventory 与 fixture。
