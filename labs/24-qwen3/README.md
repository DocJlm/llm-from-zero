# Lab24：Qwen3首发配置、GQA缓存和候选答案统计

默认只用Python3.12标准库。八份固定配置随实验提供；不下载权重、加载模型或调用API。

实验将三种结果分开保存：

1. 配置和矩阵形状推导的参数/KV算术。
2. 原创0/1候选记录的平均正确率与pass@k。
3. 论文表21的增量成本比例、表22选定指标的准确转录。

后两种不能混成“本实验跑出的Qwen成绩”。没有语言能力或GPU峰值测量。

## 文件

| 文件 | 用途 |
|---|---|
| `qwen3_evidence.py` | 默认标准库算术与新目录保存 |
| `configs/*.json` | 八型号原始config，字节保持来源文件 |
| `sources.json` | 每份配置的固定URL、commit和SHA256 |
| `check_examples.py` | 16组检查；含所有n≤8候选组合的独立枚举 |
| `template_probe.py` | 可选本地小分词器实验，没有自动网络获取 |
| `requirements.txt` | 默认无第三方依赖 |
| `requirements-tokenizer.txt` | 仅可选模板实验的固定库 |
| `LICENSE-Qwen3-configs.txt`、`license-sources.json` | 配置的上游完整许可，以及八个固定提交的许可来源 |

版本范围是2025首发命名型号0.6/1.7/4/8/14/32B和30B-A3B/235B-A22B。固定仓库提交为2025-07-26，模板包含发布后的修订；不声称恢复2025-04首发当天全部文件。后来的2507/Next等不在本实验结构合同里。

八份 `config.json` 原样复制自 Qwen 官方模型仓库，仅在本地按型号重命名。分别获取同一固定提交的 `LICENSE`，八份字节相同，故保留一份完整的 Apache License 2.0 文本；其中的 `Copyright 2024 Alibaba Cloud` 原样保留。精确链接与 SHA256 见 `license-sources.json`，`sources.json` 记录配置本身。此处许可说明针对这些配置文件，不推断论文的许可，也不表示 Qwen 为本教程背书。

## 默认运行

从项目根目录：

```text
python -X utf8 labs/24-qwen3/qwen3_evidence.py
python -X utf8 labs/24-qwen3/check_examples.py
```

参考环境Python3.12.10，CPU。代码只做整数和分数计算，没有随机训练，不要求相同硬件。

默认不写文件；要保留报告：

```text
python -X utf8 labs/24-qwen3/qwen3_evidence.py --output labs/runs/qwen3-first
```

输出目录必须不存在。报告包含程序SHA、sources文件SHA、八份配置来源、完整分项和构造数据；已存在目录拒绝覆盖。检查脚本还从其他临时工作目录执行默认CLI，确认默认模式不会在那里写文件。

参考摘要：

```text
models: 8
parameters_06b: 596049920
mean_accuracy: 7/16 = 0.4375
pass_at_4: 3/4 = 0.75
cost_ratio: 45/448 = 0.10044642857142858
```

## 参数和资源口径

对无bias的首发结构，输入/输出表按是否绑权算Vd或2Vd。每层Attention计四个投影2dh(q+kv)，Norm为2d+2h，Dense MLP为3dI。MoE把前馈变成E×3dI，并加入路由dE；所有层后加最终Norm的d。

QK Norm的128个权重沿头共享。MoE的I来自moe_intermediate_size，不是另一个备用intermediate_size。只计选中专家路径时将E改为k，但其余模块不同比缩小；这套路径口径不等于实际FLOPs或所有参数均逐token被读取。

固定结构算出的独立参数量：

| 型号 | 独立参数 |
|---|---:|
| 0.6B | 596049920 |
| 1.7B | 1720574976 |
| 4B | 4022468096 |
| 8B | 8190735360 |
| 14B | 14768307200 |
| 32B | 32762123264 |
| 30B-A3B | 30532122624 |
| 235B-A22B | 235093634560 |

条件内存分项：

- BF16独立权重：总参数×2字节，包括全部专家，绑权只算一份。
- GQA原始KV：2×层数×B×T×KV头数×head_dim×KV元素字节数。
- 默认B=1、T=32768、KV每元素2字节，GiB按2^30字节。
- 不计激活、通信、工作区、分页额外空间、重复存储或加载峰值；不声明任何设备的最低容量。

调整批量、长度或元素精度会按公式缩放缓存，不会自动改变共享模型权重。函数拒绝非正整数或超出当前结构合同的配置；它不是通用Transformer配置解析器。

## 候选统计口径

原创四题各四个0/1标签。原组正确数0/1/2/4，改后为0/2/3/4。

每题等权平均正确率先算每题c/n，再平均。若题目候选数不同，这不等于把所有候选混成一个大样本池。pass@k使用从已有n条记录中均匀、不放回选k条的至少一次成功比例：

```text
1 - C(n-c,k) / C(n,k)
```

当n-c<k时，C(n-c,k)=0。k须为1到n之间的整数，空记录没有默认分数。使用Fraction保存精确有理数；没有用1-(1-p)^k替代有限候选组合。

原组平均7/16、pass@2=7/12、pass@4=3/4；改后平均9/16、pass@4仍3/4。这是解释指标的构造输入，不是模型答题轨迹。

论文证据数字来自[Qwen3报告v1](https://arxiv.org/pdf/2505.09388v1)，表21的1800/17920仅表示从同一个离线蒸馏8B检查点出发，数学/代码后续两分支的GPU小时比。不能计算成完整预训练成本、实际墙钟时长或对其他模型的普遍提速。

## 可选本地模板检查

只有这一部分需要附加库。已有课程固定环境可直接运行；独立环境可安装：

```text
python -m pip install -r labs/24-qwen3/requirements-tokenizer.txt
```

要求Transformers4.57.6、tokenizers0.22.2、Jinja2 3.1.6。仅加载分词器，不创建模型。要准备的是[Qwen3-0.6B固定提交](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)的两个文件，放在同一文件夹：

| 文件 | SHA256 |
|---|---|
| tokenizer.json，约11.4MB | `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4` |
| tokenizer_config.json | `d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101` |

不需要model.safetensors。研究缓存目录不随项目发布；已有缓存才能直接使用本地路径。将下面路径替换为实际文件夹：

```text
python -X utf8 labs/24-qwen3/template_probe.py --tokenizer-dir "你的本地文件夹"
```

可追加 `--output 一个不存在的新JSON文件路径` 保存。缺文件或摘要不同立即报错，脚本不下载补齐；使用local_files_only=True、trust_remote_code=False。

参考观察：

- 默认在assistant角色起始处等待生成。
- 硬enable_thinking=False额外提供空think块。
- 软/no_think留在用户文本里，不被Jinja转成另一个算法开关。
- 新用户问题之前的旧assistant思考删除，最终答案保留。

这四个小例子不覆盖所有工具/角色组合。源码调查已发现同轮工具流程可以保留思考，不能把这个旧历史例子推广成“所有历史一律清空”。更不能将模板渲染当模型服从率或题目准确率。

## 有意义的检查和复现范围

16组检查包括：小矩阵逐项计数、绑权只省一张表、八个精确总数与先前meta核对结果一致、显式head_dim、专家宽度、选中专家路径、KV长度/批量/精度缩放、Q/KV头反例、权重使用全部专家、输入边界、n≤8的所有正确数/k与组合枚举、等权问题均值、同覆盖但均值不同，以及拒绝覆盖。

默认实验无需GPU。它复现的是公开配置的算术，不复现Qwen训练；可选分词器复现输入序列化，不复现真实回答。
