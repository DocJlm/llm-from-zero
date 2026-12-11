# 编号 128004 在两版分词器里指的是什么

2026-12-11。接续[模型结构图中的家族矩阵](algo-topic-gallery-20261211.md)和[Llama 代际页](../../docs/zh-cn/models/llama-history.md)。[Llama 3 论文的分词段](https://arxiv.org/html/2407.21783v3)介绍了普通词表的组成。这里把一个变量固定下来，让两份公开代码读取**同一份**普通词表，再分别问它们怎样分配特殊编号。不能由此断言两个原始发行包的词表文件本来就相同。

- [llama3 仓库的实现](https://github.com/meta-llama/llama3/blob/a0940f9cf7065d45bb6675660f80d305c041a754/llama/tokenizer.py)取 `a0940f9c`。核读 Tokenizer 构造、特殊表、停止集合和编码分支。ChatFormat 及完整对话行为不在本次检验范围。
- [llama-models 仓库的实现](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama3/tokenizer.py)取 `0e0b8c51`。核读同类段落以及[词表读取函数](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/tokenizer_utils.py)。两次都使用这个仓库同一提交的 `models/llama3/tokenizer.model`。
- 两个位置的 LICENSE 均有 Meta Llama 3 Community License Agreement 标题及 2024-04-18 版本日期。保留各自的文件与散列，未将两份文件视作逐字相同，未复制模型文件或作者实现到读者包。[六份输入的 Git 对象与散列](../manifests/llama-token-fields-20261211.json)

## 同样能放 128,256 项，装进去的内容可以不同

逐行取出 128,000 个可合并字节串。编号连续且每一个单字节都有入口。对两版各把 128,000 个编号逐一解码到字节，对回原文件。再看编号 128000 到 128255 的特殊表。每版都能把自己的 256 个特殊字符串在显式允许时编码为一项，也都能解码回来。

| 问法 | 结果 |
| --- | ---: |
| 特殊字符串在两份表中都出现 | 251 |
| 同一个字符串，编号也相同 | 7 |
| 字符串相同但编号变了 | 244 |
| 从同一个编号去查，得到不同字符串 | 249 |

第一个表里 `<|reserved_special_token_2|>` 占 128004，第二个表把同样的名字移到 128012。后者的 128004 留给 `<|finetune_right_pad_id|>`。两份类的 `pad_id` 分别是 −1 和 128004。前者的 −1 不在普通词表与特殊表的非负编号中，不应拿它直接当成一个可查的词表项。

## 三种容易看漏的输入

1. 原创短句“纸船靠岸了。”在本次两套设置中都给出 113292、106670、110445、111418、35287、1811。这个例子恰好一字或一标点一项，不能当普遍比例。
2. 独木舟字符 U+1F6F6 的编号为 9468、249、114。逐项还原的十六进制字节是 `f09f`、`9b`、`b6`。三个片段单独严格解码为 UTF-8 全部失败，合起来才能复原原字符。
3. 字面文字 `<|eom_id|>` 在默认入口两边都拆成七个普通编号。显式允许特殊项以后，第一版仍然给七个，第二版给一个 128008。相同条件下 `<|eot_id|>` 两版都是 128009。两份类的停止集合分别含 128001、128009 和 128001、128008、128009。这只描述分词代码声明的选项，未调用服务端生成器。

## 复查方法

用 tiktoken 0.12.0，在项目根目录执行下列两行。[程序](llama-token-fields-20261211.py)先校验 Git blob 与 SHA-256，随后在临时目录载入官方 Python 分词实现，使用独立的 tiktoken 缓存。没有下载或运行神经网络权重。

~~~sh
python -I -B -X utf8 research/reading/llama-token-fields-20261211.py --fetch --output first.json
python -I -B -X utf8 research/reading/llama-token-fields-20261211.py --output second.json
~~~

另指定临时空目录取回六份文件，共 2,224,686 字节。第二次禁用 socket 连接再跑，两份结果与[登记的十二组输入](llama-token-fields-20261211.json)逐字节相同。将一次性副本中的词表换为无效字节后，入口在加载代码前拒绝，既有结果文件保持原样。
