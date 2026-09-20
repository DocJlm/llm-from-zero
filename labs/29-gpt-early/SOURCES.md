# Lab29 来源与使用范围

2026-09-20。此目录中的实验程序为本书原创。没有复制上游模型、优化器、分词器实现，也不再分发其词表/合并文件或权重；默认报告只包含公开结构事实、原创构造输入和实际分词测量。可选探针在用户已有目录中校验并调用原始编码模块。

## 论文

- GPT2018：[Improving Language Understanding by Generative Pre-Training](https://cdn.openai.com/research-covers/language-unsupervised/language_understanding_paper.pdf)，12页。PDF SHA256 `eb81a65e0856bd38e855e1f1de6ee12e7c3eb92ae05c8270d345a475beb631d0`。采用§3目标/输入、图1、固定源码形状；未将论文的经验分数当实验实测。
- GPT-2：[Language Models are Unsupervised Multitask Learners](https://cdn.openai.com/better-language-models/language-models.pdf)，24页。PDF SHA256 `d9d852e2894556e73f53cb22b7c605a9643d6f0b19bf604b429ed6192fa24f4e`。采用分词/架构/协议，精确参数按发布配置核算。
- GPT-3：[2005.14165v4](https://arxiv.org/abs/2005.14165v4)，75页，2020-07-22。PDF SHA256 `97fd272f1fdfc18677462d0292f5fbf26ca86b4d1b485c2dba03269b643a0e83`。采用任务评分、附录B边界说明与D.1近似计算量；没有重建全部训练实现。

## 固定代码与元数据

2018仓库：[a69b5c43b0452462890bca8ff92fb75dee9290cf](https://github.com/openai/finetune-transformer-lm/tree/a69b5c43b0452462890bca8ff92fb75dee9290cf)。核查`model/params_shapes.json`、`train.py`分类头/归一化/辅助目标及`text_utils.py`。它的仓库是MIT许可，但本文没有由此推断论文或BooksCorpus许可。

GPT-2仓库：[9b63575ef42771a015060c964af2c3da4cf7c8ab](https://github.com/openai/gpt-2/tree/9b63575ef42771a015060c964af2c3da4cf7c8ab)。原始`src/model.py`负责矩阵形状、绑权与缓存语义；四档官方配置由其下载脚本的官方存储路径取得：

- [124M hparams](https://openaipublic.blob.core.windows.net/gpt-2/models/124M/hparams.json)：`d9d56e4121c427164e0c55c6f03c08e1daf9002b9b672825112d19097b680318`
- [355M hparams](https://openaipublic.blob.core.windows.net/gpt-2/models/355M/hparams.json)：`310dfdb1f0c786b79d93459eaa470f3978d873bdc3e1f9fed1cad24d9dd0b1f6`
- [774M hparams](https://openaipublic.blob.core.windows.net/gpt-2/models/774M/hparams.json)：`55485135775c1ed186dd09e372e74d2617ee7dc2cf7b54de26960fb5192dbacf`
- [1558M hparams](https://openaipublic.blob.core.windows.net/gpt-2/models/1558M/hparams.json)：`647420ef8cf586f8933899000aa50c1996eaca50e4dc6fbd25bfdc64f4207bbf`

这些模型元数据的结构数字录入原创计算脚本，没有复制四份完整配置文件。存储端URL本身不是Git提交；用各文件SHA固定此次内容。

## 可选真实分词的三份输入

| 文件 | 官方URL | SHA256 |
|---|---|---|
| `src/encoder.py` | [固定源码](https://raw.githubusercontent.com/openai/gpt-2/9b63575ef42771a015060c964af2c3da4cf7c8ab/src/encoder.py) | `84caddd892377b74de8b61f1fdf2437de9dc025c2f3bc73a981edcb0605e4f9a` |
| `models/124M/encoder.json` | [官方词表](https://openaipublic.blob.core.windows.net/gpt-2/models/124M/encoder.json) | `196139668be63f3b5d6574427317ae82f612a97c5d1cdaf36ed2256dbf636783` |
| `models/124M/vocab.bpe` | [官方合并文件](https://openaipublic.blob.core.windows.net/gpt-2/models/124M/vocab.bpe) | `1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5` |

GPT-2使用[Modified MIT License](https://github.com/openai/gpt-2/blob/9b63575ef42771a015060c964af2c3da4cf7c8ab/LICENSE)。如你复制或分发它的实质代码/文件，应保留原许可；本Lab的原创中文输入和输出ID测量明确标注为官方分词器产生，不包含语言模型生成文本。论文版权不由代码许可推断。
