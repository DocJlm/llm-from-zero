# 为什么一个三字节的“书”有时会被计成六个字节

CS336 采用固定的 **Spring 2026、Version 26.0.3** 作业一。47 页 PDF 中核读并目视查看第 11 页 2.6.2 节，配套读了测试中将 GPT-2 可打印词表还原为 bytes 的加载函数。作业要求先把各 token 的字节拼在一起，再对整个串解码；任意输入编号组成的串可能不是有效 UTF-8，此时可以显示替换字符。展示一个字符串和计算原始字节数，是两个不同的操作。[CS336 固定版本](https://github.com/stanford-cs336/assignment1-basics/blob/a158843b20107949f1a8d7df1b05cd33b9166712/cs336_assignment1_basics.pdf) · [测试夹具加载函数](https://github.com/stanford-cs336/assignment1-basics/blob/a158843b20107949f1a8d7df1b05cd33b9166712/tests/test_tokenizer.py#L38-L75)

nanochat 的 2026 年 7 月 3 日提交改变了字节长度表的生成方法。其父版本逐 ID 先得到一个可显示字符串，再用 UTF-8 编码并数长度。修订版本通过 ID 识别特殊 token，对普通 token 直接取原始字节。两版循环均已从原件实际执行。另核当前所取提交 92d63d4e 中的同一循环；其长度表与修订版相同。[固定修订及其父版本](https://github.com/karpathy/nanochat/commit/2ce972a3696b92b0ed1c74ed2af7b6c465b50b0d) · [后续版本的字节表](https://github.com/karpathy/nanochat/blob/92d63d4e8bb4df75c3b71618f31ddde2378b2bcd/scripts/tok_train.py#L76-L88)

在 CS336 的 GPT-2 测试词表上，一共有 50,257 个 ID，其中 340 个 ID 两版给出的长度有差别。“书”的编号 20046、99 对应字节片段 e4 b9 和 a6。两个片段拼起来是完整的三个字节；若逐个解成字符串并重编码，两个替换字符会占六字节。“🙂”由 f0 9f 与 99 82 组成，四个原始字节在旧计法下得到九个。这是该测试词表上的计算。nanochat 提交说明另述其 32K 词表的数目和估计影响，二者使用的词表不同。[六个输入与全部 ID 的对照](nanochat-cs336-bytes-20261210.json)

进一步直接运行 nanochat 固定的 `evaluate_bpb`。让一个 CPU 模型给每个词表项相同的 logit，两批都含“书A”的三个普通目标，一批还含特殊 token，另一批另含负标签。这样分别走到快速索引和屏蔽负标签的代码分支。六个普通目标共贡献 $6\log_2(50257)$ 比特，特殊 token 和被屏蔽位置不贡献分子或分母。旧表与新表得到的分母为 14 和 8，实算分别为 6.693016 与 11.712778 bits/byte。若输入只有特殊 token 和负标签，函数在总字节数为零时返回正无穷。此次没有启动跨进程归约、训练模型或重跑项目排行榜。[原计分函数](https://github.com/karpathy/nanochat/blob/92d63d4e8bb4df75c3b71618f31ddde2378b2bcd/nanochat/loss_eval.py) · [运行程序](nanochat-cs336-bytes-20261210.py) · [文件、许可与版本来源](../manifests/nanochat-cs336-bytes-20261210.json)

后续适合接入第五编可逆分词与第七编模型验证。练习先让读者手工拼两片字节，再从保留的预测损失核出分母变化。CS336 的此条记录是选读，不计整份作业或测试套件已完成。

正式评测入口先用单设备批量、序列长和进程数算出一个全局步包含的位置数，再把请求预算向下取整为全局步的整倍数。另实际执行了固定入口的这三段语句。用 2 × 3 × 2 = 12 个位置一整步，请求 11、12、23、24 个位置，实际分别取 0、12、12、24。零步时计分函数返回正无穷；有步骤时仍要由有效目标和字节表决定分母。[正式入口](https://github.com/karpathy/nanochat/blob/92d63d4e8bb4df75c3b71618f31ddde2378b2bcd/scripts/base_eval.py#L200-L216)
