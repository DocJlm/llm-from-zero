# 503–504 与 Lab21：来源、设计与实际核查

日期：2026-09-19。作者负责草稿和 Lab21，root 负责移动到 docs、全站集成与浏览器验收。正文案例、短语料、手工矩阵、权重初值和练习独立设计；没有沿用 easy-vibe 的课程内容。

## 实际阅读范围

这份记录描述本批实际读到的范围，不把网页入口、搜索结果、下载或既有教材复用增算成全文阅读。

| 来源 | 固定版本与实际阅读 | 用途/边界 |
|---|---|---|
| [PyTorch Embedding](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Embedding.html) | 2.8；技术 API 正文、参数、shape、notes、示例与 from_pretrained 正文，网页抽取行66–186 | 普通 lookup、默认频次缩放关闭、padding 路径、max_norm 原地行为、稀疏梯度限制。没有运行 sparse/max_norm 专题，也不写入本章实验结论。 |
| [PyTorch Linear](https://docs.pytorch.org/docs/2.8/generated/torch.nn.Linear.html) | 2.8；技术正文、参数/shape/初始化说明和示例，抽取行66–103 | 输出权重布局 (out,in)；输入前导维度保留。这里初值全部手工覆盖。 |
| [PyTorch CrossEntropyLoss](https://docs.pytorch.org/docs/2.8/generated/torch.nn.CrossEntropyLoss.html) | 2.8；技术正文、两种标签合同、带权公式、ignore_index/reduction/平滑参数、shape及示例，抽取行66–149 | 复核此前408已经读过的主要合同，不重复增算新来源；Lab21明确没有类别权重/标签平滑，只使用类别索引。 |
| [Press & Wolf 2017 PDF](https://aclanthology.org/E17-2025.pdf) | EACL2017短论文；摘要、§1、§2、§3完整阅读（PDF1–3页）；§4开头至4.1开头及网页呈现的表2/3仅部分看过 | 用于输入/输出表及绑定后的梯度路径解释。没有读完结果、所有实验或参考文献，不能登记整篇全文已读，也没有复现它的性能结论。 |

论文 PDF SHA256：
`b645b69cf2adba038397e3c9cd72a754158a70164b4475c048eff6717ba0d44c`。

另实际渲染并查看 PDF 第2、3页（印刷页158、159）：确认输入表 U / 输出表 V、绑定 U=V=S、输入与输出两条路径贡献相加、翻译模型中的三向绑定段落和表1所在位置。临时 PNG 仅用于视觉核查，不作为本书配图。公式使用原文列向量约定；本书改用一贯的行向量 `h @ W.T`，不能照搬形状。

原文 §3 的逐时刻输入行更新讨论有自己的简化设定。本书对查表使用一般的“对所有出现位置累加上游梯度”公式，并用重复编号的不同上游梯度验证，不把论文文字扩展成任意上下文模型只会更新当前 token 一行的通用结论。

### 本地官方源码

实际安装 Torch `2.8.0+cpu`，构建标识 `torch.version.git_version=a1cb3cc05d46d198467bebbb6e8fba50a325d4e7`。读取的是以下函数的完整 Python 定义与其附带 docstring，不是整个文件全文：

- `nn.Embedding.__init__`、`reset_parameters`、`_fill_padding_idx_with_zero`、`forward`。
- `torch.nn.functional.embedding`：包括 padding 解析、max_norm 路径和最后调用，不进一步追踪 C++/CUDA kernel。
- `nn.Linear.forward`：调用 `F.linear(input, weight, bias)`。

对应文件 SHA256（SHA 锁定整个文件，不表示整文件已读）：

| 文件 | SHA256 |
|---|---|
| torch/nn/modules/sparse.py | `f2303c3ce33cda96c5128a58a3634458eeca070bcc6fba3d5bca93567f727f43` |
| torch/nn/modules/linear.py | `58b8ce1f2a2889ffac1f7817522daef466505ecd5123d179a5d86c1b75afff70` |
| torch/nn/functional.py | `fc13e05f04b956964dcdf7ddb89d4cd5560c9e791492f8b52fc4e80a9052cf7f` |

安装前提沿用本课程前面已经核过的2.8 CPU wheel与 NumPy2.5.3/Python3.12条件；本批没有新安装或修改依赖，不计为新的软件安装实测。

## 从资料转成教学的选择

503从一张4×2手工表起步。先把输入编号与连续特征区分，再解释 (B,T,C)；用 one-hot乘矩阵揭示查表，随后对重复行做真正反向验证。为了避免 padding 特殊梯度破坏“二者梯度相同”的表述，推导显式限定普通 lookup，无 padding/max_norm/频次缩放。

输出头放在查表之后介绍，解释同样是 V×C 矩阵却承担相反方向的数据映射。绑定的是同一个 Parameter，不是相等数值。单独加入 padding 共享输出反例：有效输入只含编号1，编号0仍因候选输出参与分母而获得梯度；这比说“padding行永远不变”更准确。

504先列 BOS→首token、末token→EOS 的逐位置表，再从条件概率乘积得到 CE。用 (1,3,3) 小张量手算有效分母2，明确类别数3没有随着一个位置被忽略而减少。接着用两位置求和反例解释 ignored logits 梯度零不推出对应输入表示梯度零。

打包同时记录两种不同规则：跨文档标签不计分，允许访问矩阵在因果下三角内再按文档隔离。当前模型只有 lookup+head，不调用 Attention；矩阵是精确数据约定，不能宣传成已实现 Transformer。

## 实际执行与边界

环境：Python3.12.10 / Torch2.8.0+cpu / NumPy2.5.3，CPU float64，Torch线程1。种子42，但全部模型参数随后被确定公式覆盖。

正式报告：`research/reading/language-objectives-run-20260919/report.json`。

- 主程序 SHA256：`44de3557d5f2de7875da89be079c69956dd0702bba0cf2a7c6bb7d76591ec9ce`。
- 正式报告 SHA256：`95ee4c36693a9201c34dcdcebdb2970209a75dc1fcd22e774b85e5f41530bce3`。
- 只执行1次普通SGD更新，学习率0.1；形状(3,8)、有效目标13、参数1566。
- 损失真实变化 `5.604626351770514 → 5.60132337479518`；均匀基线 `log261≈5.564520407322694` 更低，没有训练质量宣传。
- 未调用API、未下载模型权重、未使用云资源，没有更换共享环境。

独立验证器 `language-objectives-verify.py` 不导入 Lab20/21作为答案；用 NumPy从原文UTF-8字节重做两轮确定合并、文档包装、标签与mask、softmax/logsumexp、逐位置梯度、输入行scatter累加、输出矩阵梯度、参数更新和更新后loss。也完整核对了共享输入/输出探针的梯度相加。

实际执行两章全部9个Python代码块，每个分别保存临时脚本、独立进程运行；22组行为/数值检查通过。结果保存在 `language-objectives-validation.json`，含各块stdout与测试名称。12个答案容器的数量由脚本确认；12道题的数学和解释由作者逐题人工审读，容器计数不证明答案正确。

没有做：网页构建/移动端/公式渲染，GPU行为与性能，全上下文网络，大规模语言建模，质量或泛化评测。论文后半部分不是本批已读范围；没有因此追加无关完整论文阅读承诺。

## 作者末检与交接

两篇全文、全部练习及答案已人工回读；shape、首尾移位、mask分母、特殊ID与源码常量一致。README说明默认不落盘/新目录拒覆盖和Lab20相对依赖。未覆盖此前Lab20任何正式输出。

草稿的实际发布目标为 `docs/zh-cn/course/05-text-language/embedding.md` 与 `next-token-objective.md`。先修是502→503→504；related ID已核现有元数据。草稿保留在分配目录中，等待root移动窗口与独立审校，不直接改docs或共享配置。

### root 集成记录

后续已由root完整审读两章、12题和Lab21，移动到上述docs路径，重跑验证器通过9正文块/22检查及独立NumPy复算。504三条手机宽公式按数学等价方式分行或拆开有效/忽略位置；代码和正式实验输出未变。最终70篇构建17.18秒通过，详见`research/claude-and-language-objectives-browser-review.md`。上一段保留作者交接时状态。
