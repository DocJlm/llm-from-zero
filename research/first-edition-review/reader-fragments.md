# 链接打开后，读者落在哪一行或哪一页

2026-12-13。以 [两种本地构建的 5,303 次站外引用](reader-links.md)为起点，902 处带有 `#` 后的定位，按完整地址去重得到 756 项。按用途分别复核，原始响应和资料只在本地，提交[结果与摘要](reader-fragments-checked.json)。

| 目标 | 不同定位数 | 实际看到的结果 |
| --- | ---: | --- |
| 源文件行号 | 274 | 168 个公开文本文件，首尾行有序且均在实取文件行数内。保存 Git 对象号和 SHA-256，见[行号记录](reader-links-evidence.json) |
| PDF 物理页 | 332 | 93 份文件，页号从 1 起，无越界。其中 4 个地址指向代码平台预览，另外读取同一版本的底层文件。Li 等人的 PDF 遇到一次代理连接故障，重试取得 10 页文件，所引第 6 页存在 |
| HTML 原样标识 | 136 | 页面响应里有对应 id 或锚点 name |
| GitHub 的带前缀标识 | 10 | 找到 `user-content-` 加指定文本的标识，单列。未在远端浏览器核验平台脚本如何滚动 |
| 旧定位未找到 | 4 | 信息论教材 1 个，监控手册 1 个，PyTorch 2 个。共出现 8 次 |

本轮不以页数核对代替阅读，也未保证网页预览器会执行 `#page=`、原生阅读器与网页页码一定相同。地址能打开仍须判断引用内容和教材采用的版本。下载时没有执行外部代码，未把上游 PDF、页面、安装脚本打入教材。

## 七页改动

- [熵与交叉熵](../../docs/zh-cn/course/03-math-ml/logarithms-entropy-cross-entropy.md)的旧章地址发生跳转。核对 [新版的熵定义](https://d2l.ai/chapter_mdl-information-theory/mdl-information-theory.html#entropy)和 [KL 定义](https://d2l.ai/chapter_mdl-information-theory/mdl-information-theory.html#the-kullbackleibler-divergence)，沿用分布顺序，保留旧版核查信息。同步更新原资料面板及已经能跳转的熵入口，另核[交叉熵的分解式](https://d2l.ai/chapter_mdl-information-theory/mdl-information-theory.html#cross-entropy)，在[多分类课](../../docs/zh-cn/course/03-math-ml/multiclass-softmax-cross-entropy.md)把独热标签作为权重，与前面信息论的符号逐项对照。七页合计改动十一处。
- [基准测试](../../docs/zh-cn/course/13-inference-deployment/benchmark.md)对照 [Google SRE 的延迟小节](https://sre.google/sre-book/monitoring-distributed-systems/#xref_monitoring_golden-signals)。新增十次请求的假设算例，九次成功各一秒，一次报错只用 0.01 秒，混合均值降到 0.901 秒。它解释为什么应分组统计，没有作为压测数据。
- 在 [PyTorch 版本页](https://pytorch.org/get-started/previous-versions/)取回的 HTML 中，v2.8.0 和 v2.9.1 两个标题都用了 `v260`，同名 h3 共十个。用这个片段不能唯一指向指定版本。核到两版下 CPU 和 cu126 的命令，正文和资料入口改成打开版本页、页内查找版本号、核对系统和命令。涉及 [张量](../../docs/zh-cn/course/04-neural-networks/torch-tensors.md)、[设备](../../docs/zh-cn/course/04-neural-networks/cpu-to-gpu.md)、[训练迁移](../../docs/zh-cn/course/07-first-training/moving-training-to-gpu.md)与[复现目标](../../docs/zh-cn/labs/replication-target.md)。未据此重装软件或声称 GPU 验证。

## 检查边界

[初查脚本](reader-fragments.py)解析返回的 HTML，在内存中用 PyMuPDF 打开 PDF。环境缓存中的 `fragment-scan.log` 保留各次测量，`fragment-fix.log` 保存更正目标的另查结果。独立复核用 [比较程序](reader-fragment-review.py)。这里只把 4 个失效片段和三个随章迁移的入口按实际变化记账，没有把旧快照拼成一次新的全量测量。

[逐页重渲染](reader-fragments-render.json)取 `f50d6a98b` 和 `6db0a880e` 的七份 Markdown，使用教材的 VitePress 配置和资料列表解析器，核对 30 条资料与对应版本目录。119 个标题标识和 272 处公式的 TeX 序列均保持不变。把更改映射到前一轮静态站的全量链接，保留页脚的 easy-vibe 署名，得到 2,017 个不同站外地址、896 处带片段的引用、754 项不同定位。已知四个失效片段均不再引用。此处只复核改变的七页，未重跑最终全站。两轮更新后分别运行 `npm test`，各 637 项通过，无跳过。最后一次日志 SHA-256 为 `9592f373203e75db3422bc90daa2942a48581f81d14e2df53f890df2ff2cd8d7`。

## 与上一轮整站记录如何衔接

[本地整站传输](reader-links-transport.json)核的是 `f50d6a98b`。任务先逐项比对 Git 里的公开资源，再打包并通过回环服务器传输。剔除两个占位文件后，6,244 个站内文件共 800,883,312 字节，压缩包 298,260,552 字节。加上 29 个独立附件共传输 1,036,929,387 字节。重读解包后的每个文件，树摘要为 `d06e853da934305079e6aad66aebf3c653951c5c8fe59a0adff3f6885ffb89b8`，与打包前一致。另在本地分包站 HTTP 核 748 个页面、搜索与入口资源，以及其余 5,496 个文件。比上一轮的 6,241 项多出 3 项，分包站搜索索引由 181 片变为 184 片，其他类别文件数量没变。没有推送标签或发布附件。

已有完整 Git 历史、没有上游缓存的工作区，可在根目录运行以下命令。它核对记录之间的哈希、请求与片段计数、行号页码、变更前后 Git 原文、传输和回读数据，不重新下载网站。

~~~text
python -B -X utf8 research/first-edition-review/reader-links-offline.py
python -B -X utf8 research/first-edition-review/reader-links-offline-faults.py
~~~

第二条命令在内存里分别修改文件数量、联网标记、索引字节数、行号或页码边界、地址统计、正文和链接等字段。12 组变更均触发断言，切回未改记录后通过。这只能检出所测的矛盾，不能独立证明远端服务是否可用。

需要重新生成七页记录时，在 `6db0a880e` 对应网站输入上用 [VitePress 渲染脚本](reader-fragments-render.mjs)。生成新版 [片段比较记录](reader-fragments-checked.json)还需要同批被忽略的探测缓存。最终冻结前仍须重建全站，再核来源、资料分发权、外部定位和真实线上行为。
