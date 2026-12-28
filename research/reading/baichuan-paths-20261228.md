# 模型目录多了一层，训练参数能不能对上

重读 Datawhale [百川目录的固定版本](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/BaiChuan)。[逐文件记录](baichuan-paths-20261228.jsonl)对回[系统组原始清单](systems-corpus-coverage-audit.jsonl#L493)的 493–497、499、500 行。四份 Markdown 的正文和代码均重读。Notebook 读完 28 格文字与代码，另核部分保存输出。两张配置图只看可见范围。没有新增通读篇数，也没有改动早期的遮挡标记。

## 先分清下载位置与加载位置

四份教程一共写了五次模型下载，全部把版本设为 v1.0.4，指定同一个缓存根目录。只数前三份教程中写出完整绝对目录的代码位置，FastAPI 三处、WebDemo 一处、LangChain 一处。对照结果如下。

| 位置 | 缓存根目录以下的部分 |
| --- | --- |
| 固定版本的下载函数走带作者名的分支 | baichuan-inc/Baichuan2-7B-Chat |
| 五处绝对目录 | baichuan-inc/Baichuan2-7B-Chat |
| [第 11 张配置图](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/BaiChuan/images/image11.png)第 191 行 | model/baichuan-inc/Baichuan2-7B-Chat |

核对教程指定的 [ModelScope 1.9.5 发行文件](https://pypi.org/project/modelscope/1.9.5/#files)。先在[仓库版本的工具函数](https://github.com/modelscope/modelscope/blob/v1.9.5/modelscope/hub/utils/utils.py)看到模型标识怎样分成作者名和模型名，再对[下载入口](https://github.com/modelscope/modelscope/blob/v1.9.5/modelscope/hub/snapshot_download.py)与[缓存类](https://github.com/modelscope/modelscope/blob/v1.9.5/modelscope/hub/utils/caching.py)查传参与返回值。wheel 中入口第 74、76、163 行和缓存类第 135 行能对上这个分支。临时下载目录不等于返回给加载端的目录。原实例是否另设了链接、移动过文件或由镜像预置了目录，现有材料无法确定。没有安装这套软件或下载模型。

[第 10 张图](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/BaiChuan/images/image10.png)第 22 行的名字与第 11 张图第 191 行的键能对上。红框分别压到了第 20、192 行的一部分，保留未知。第 10 张图还把嵌入模型和语言模型的设备分开。检查“配置完成”时，先找实际选中的键，再逐个跟到目录，最后对照下载函数的返回值。单独看模型列表无法确认目录存在。

## 一条输入的回答标签在哪里

第四篇的第一份输入示例拼成了 `instrution`，处理函数按 `instruction` 取值。去掉注释并按语法树对照，Markdown 的预处理函数与同目录 Notebook 第 7 格相同。第 9、10 格显示第 0 个样本，紧随其后的标签解码却选第 1 个。把这三个输出直接并排看，会把换样本误读成换了答案。

只重建“前缀不计损失、拼接回答、从右侧截到 256 个位置”这三步。用三个自拟的回答编号加一个结束编号，按预测下一个词元的位置核保留情况。前缀长度依次取 251 到 257，可监督目标数为 4、4、3、2、1、0、0。在第 253 个前缀位置之后还装得下三个回答编号，结束编号却已丢失。不能通过“存在非空标签”认定答案的结束方式也受到了监督。对照[回答标签课](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md)。

| 记录 | 轮数 | 学习率 | 写入目录末段 | 重载示例 |
| --- | ---: | ---: | --- | --- |
| 第四篇 Markdown | 3 | 0.00005 | Baichuan2 | Baichuan3/checkpoint-600 |
| 同目录 Notebook | 4 | 0.0001 | Baichuan6 | Baichuan5/checkpoint-1100 |

第 23 格保存的训练结果写到 932 步。重载路径里的 1100 超过这个数，旁边的注释又写 600。这些证据不能把三者认作同一次训练。Markdown 开头的 Notebook 链接指向 DeepSeek 路径，本次对照对象据固定仓库中真实存在的同目录文件确定。没有执行上游 Notebook、接口、服务、训练或推理。

## 从形状独立核参数数目

Notebook 第 13 格保存的结构有 32 层，每层含 5 处命中的线性层。第 17 格的秩是 8。按 [PEFT v0.4.0 对目标的匹配](https://github.com/huggingface/peft/blob/v0.4.0/src/peft/tuners/lora.py#L201)及[两层适配器](https://github.com/huggingface/peft/blob/v0.4.0/src/peft/tuners/lora.py#L631-L632)，分别算得每层 131,072、65,536 和三个 120,832。合计 559,104，乘 32 恰为第 19 格显示的 17,891,328。若将 4096 到 12288 的融合投影换成三个独立、等宽、各自秩为 8 的分支，参数总数将增加 2,097,152。这是假设改写的算术。见[课内推导和秩 1 的反例](../../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md#packed-input-rank)。

[核对程序](baichuan-paths-20261228.py)从固定清单验证 7 个 Git 文件对象、旧记录和本机快照，按代码位置对照参数、路径和保存输出。[核对结果](baichuan-paths-20261228.json)另含发行包和所查四份源码的摘要。默认离线重算，读取已有发行包记录。追加 `--verify-wheel` 会从 PyPI 的固定文件地址在内存里核 5,390,572 字节与 SHA-256，静态解析指定的四份代码再比对，没有把发行包写入工作区。

```powershell
python -B -X utf8 research/reading/baichuan-paths-20261228.py
```
