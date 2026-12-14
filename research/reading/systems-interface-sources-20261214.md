# 数组有五个位置，为什么只找到四份附录

[Hello-GPU 的固定目录定义](https://github.com/datawhalechina/hello-gpu/blob/9abf09618682c9c65ad5dfe288ceb9fa06a8e315/docs/.vitepress/outline.mjs#L368-L409)里有 A、B、C、D 四份附录。第一次用解析器提取路径时，程序在 C 后面遇到空位。回到第 395 行，右花括号后接了两个逗号。

用静态语法树取有值的位置，得到 0、1、2、4。按这组位置新建数组，测四件事。长度是 5，有内容的位置是 4 个，调用 map 时回调执行 4 次，转为 JSON 后再读回，原来空着的第 3 号位置成了 null。用长度统计有几篇文章，会多报一份。此次没有运行上游站点，不由此推断读者页面一定出现哪种显示故障。

## 从目录走到实际内容

核对编号生成逻辑，五篇里的 20 章从第 0 章连续排到第 19 章。每一章的路径用篇前缀和章编号构成。附录另给路径。24 个目标都找到冻结文件，重新检查了字节、来源行和原有的正文阅读记录。目录里另有 138 个章节内的节条目。按章、按节、按可访问的文件分别计数，不能拿三者相加作为总课数。

本轮另看完 24 段导语，核对主题入口和章节面包屑组件。手工求和先换成树，再换成分块的局部和，能把归约引到两阶段执行。对照[第 1204 课](../../docs/zh-cn/course/12-training-systems/training-profiling.md#count-launches)，在第二轮仍调用相同核函数时要分清名字和启动次数。章节面包屑被布局直接引入，按页面源路径找当前章节。在 Markdown 里搜索组件标签会漏掉这种引用。

## 模型名不能替代路由配置

第 19 章导语和正文把 A1B 解释成每个词元选一个专家。重查 [LiquidAI 固定配置](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B/resolve/dd83f5cb02aa2938b66bba9a9998d38d0517c1f3/config.json)，每个稀疏层有 32 个候选，每个词元选 4 个。[同版模型卡](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B/resolve/dd83f5cb02aa2938b66bba9a9998d38d0517c1f3/README.md)给出总参数约 83 亿、活跃参数约 15 亿。只核模型卡中这两处参数说明，以及配置全文。配置与[此前另一提交](systems-lfm-primary-crosscheck.md)的 SHA-256 完全一致。固定模型仓库的结论无法替代上游实验具体 GGUF 文件的鉴定。本书读者正文中未检出这个模型的完整名称。

试做一次[路由计数](../../docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md)。三个词元分别选 0–3、2–5、0–3 号专家。每个词元选 4 个，这一层有 12 次分派，只涉及 6 个不同专家。不能把这三个数字互相替换，也不能直接用 4 / 32 代表整个模型需要读取的参数比例。这里只做了整数枚举。

## 其余前端代码的范围

用 [Node 解析器](systems-interface-sources-20261214.mjs)对 53 个 Vue 文件拆分模板、脚本和样式，对脚本及 14 个 TSX、两个 JSX、八个 MJS、两个 MTS 做语法分析，另对 15 份独立 CSS 与组件样式计数。输入总共 94 个位置，逐项核对原始字节后只传文件路径和摘要。没有把这些模块导入运行，未测社区项目功能，也没有把抽取语法结构算成逐行通读。

[复核脚本](systems-interface-sources-20261214.py)使用仓库固定依赖和此前分离缓存。将上面两份官方文件按清单摘要放在分离缓存的 .references/lfm25-20261214/版本号 下。原仓库与外部模型各保留自己的来源与许可范围。模型卡与配置不随教材分发。

[前批](systems-version-branches-20261214.md)后，原非媒体位置中 305 项已有实际内容或结构检查，余 67 项需按性质登记。

[逐项范围](systems-interface-sources-20261214.jsonl) · [复核脚本](systems-interface-sources-20261214.py) · [输入与结果](../manifests/systems-interface-sources-20261214.json)
