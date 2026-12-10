# 运维附录的十二篇译本对读

2026-12-10。沿用 datawhalechina/easy-vibe 的[来源清单](../manifests/datawhalechina--easy-vibe.json)、原许可记录与本地快照 `130e9b75b28b524e8cc74e615fd9733a4e2b330d`。简中已有通读记录。此次只处理 `3ac0f0813` 时[固定文本清单](../reading-audit-20261108/text-queue.json)中仍待核的 100 份运维译本。英语也只按选段记，均归到翻译重复，独立通读篇数没有增加。清单中待核从 713 条减到 613 条。

| 选段及观察 | 简中通读位置 | 译本数 | 选读非空行合计 | 结构与路径 |
|---|---|---:|---:|---|
| [CI/CD](easy-vibe-ops-ci-cd-20261210.jsonl) | [第 47 批第 1 行](easy-vibe-root-47.jsonl#L1) | 9 | 408 | [映射](easy-vibe-ops-ci-cd-20261210.json) |
| [云身份管理](easy-vibe-ops-cloud-iam-20261210.jsonl) | [第 45 批第 1 行](easy-vibe-root-45.jsonl#L1) | 9 | 440 | [映射](easy-vibe-ops-cloud-iam-20261210.json) |
| [云平台](easy-vibe-ops-cloud-platforms-20261210.jsonl) | [第 32 批第 1 行](easy-vibe-root-32.jsonl#L1) | 9 | 206 | [映射](easy-vibe-ops-cloud-platforms-20261210.json) |
| [对象存储与 CDN](easy-vibe-ops-cloud-storage-cdn-20261210.jsonl) | [第 48 批第 1 行](easy-vibe-root-48.jsonl#L1) | 9 | 200 | [映射](easy-vibe-ops-cloud-storage-cdn-20261210.json) |
| [Docker](easy-vibe-ops-docker-containers-20261210.jsonl) | [第 17 批第 1 行](easy-vibe-root-17.jsonl#L1) | 7 | 321 | [映射](easy-vibe-ops-docker-containers-20261210.json) |
| [反向代理与网关](easy-vibe-ops-gateway-proxy-20261210.jsonl) | [第 46 批第 1 行](easy-vibe-root-46.jsonl#L1) | 9 | 193 | [映射](easy-vibe-ops-gateway-proxy-20261210.json) |
| [故障响应](easy-vibe-ops-incident-response-20261210.jsonl) | [第 17 批第 3 行](easy-vibe-root-17.jsonl#L3) | 7 | 124 | [映射](easy-vibe-ops-incident-response-20261210.json) |
| [基础设施即代码](easy-vibe-ops-infrastructure-as-code-20261210.jsonl) | [第 17 批第 5 行](easy-vibe-root-17.jsonl#L5) | 7 | 116 | [映射](easy-vibe-ops-infrastructure-as-code-20261210.json) |
| [Kubernetes](easy-vibe-ops-kubernetes-20261210.jsonl) | [第 17 批第 2 行](easy-vibe-root-17.jsonl#L2) | 7 | 255 | [映射](easy-vibe-ops-kubernetes-20261210.json) |
| [Linux](easy-vibe-ops-linux-basics-20261210.jsonl) | [第 17 批第 6 行](easy-vibe-root-17.jsonl#L6) | 9 | 180 | [映射](easy-vibe-ops-linux-basics-20261210.json) |
| [负载均衡](easy-vibe-ops-load-balancing-gateway-20261210.jsonl) | [第 32 批第 3 行](easy-vibe-root-32.jsonl#L3) | 9 | 157 | [映射](easy-vibe-ops-load-balancing-gateway-20261210.json) |
| [监控与日志](easy-vibe-ops-monitoring-logging-20261210.jsonl) | [第 32 批第 2 行](easy-vibe-root-32.jsonl#L2) | 9 | 226 | [映射](easy-vibe-ops-monitoring-logging-20261210.json) |

共 2,826 个非空行位置，含跨语言相同的代码行。相同内容只展示一次，再核对应行。各 JSONL 的 `reviewed_nonempty` 是本次登记的原行号，`observation_lines` 标出直接支撑观察的子集。展示时合并连续空白，行摘要按原文去首尾空白后计算。译文另有些调查时浏览过的行未计入。没有运行上游程序、交互组件或访问其示例服务，也未核厂商报价、法规与宣传数字。

## 如何区分译本和完全相同的文件

[复核程序](easy_vibe_ops_review.py)按同一提交、同一专题的语言路径找到原件，核 SHA-256、Git blob、字节数和简中台账。逐篇对读一、二级标题和主题选段。程序还保存围栏边界、独行组件、链接与行类别变化。`shape_changes` 比较的是行类别序列，重复类别可能有多种对齐，不能拿它定位逐句漏译或证明译义等同。

- 日、阿、越文的 CI/CD 选段在地域说明后进入 3.4，简中还有 3.3。韩文负载均衡页的健康检查组件是独立标签，简中同名标签在注释内。韩文 CDN 页第九节已经到术语表，简中第九节为代码模板。德文 CDN 的访问分析段给按请求算的命中率，其他版本还可能并列按流量的式子。
- 逐版保留源文链接。相对路径按源文件目录合并，站根路径从 `docs` 查，无扩展名补 `.md`，尾斜线先查 `index.md`。共 27 处候选不在快照清单。身份管理九版中，指向提示词的目录没有相应的 `index.md`，但九版各有同级 `prompt-engineering.md`。另有对象存储九版各两处指向本节目录下的 `web-basics/url-to-browser.md` 与 `deployment/dns-flow.md`。这里只核物理路径，未判断上游服务器重写或线上链接是否有效。
- [指定围栏比较](easy-vibe-ops-checks-20261210.py)和[逐版行号](easy-vibe-ops-checks-20261210.json)仅覆盖 CI/CD 的流水线、身份管理中的四块跨账号示例、Compose 与多阶段构建、滚动更新与自动伸缩。对这些选段去掉井号开始的注释、空行和行尾空白后，保留前导缩进与简中逐行相同。这里只作文字检查，不能检验 YAML 语义或服务运行结果。

CI/CD 说明称测试失败会停止部署。示例没有独立测试步骤，远端还会从主分支拉取并重新构建。要证明交付的是哪一版，需要把测试输入与最终文件关联起来。本书另做了[两套站点构建的输入与输出核验](../first-edition-review/joint-evidence-summary.json)。云身份篇的跨账号请求目标与注释中的预期账号不同，且导读链接把文本分词引到会话令牌问题上。参见[既有核查](easy-vibe-iam-crosscheck.md)。

## 同样命中一次，少回源多少字节

取两份现有读者包的文件字节数，分别为 75,354 和 6,147,220。假设各请求一次，命中时不回源，未命中时整包回源一次。忽略协议、重试、压缩与分段请求。[构造结果](easy-vibe-ops-checks-20261210.json)使用以下两个分母。

| 已缓存的文件 | 命中请求占比 | 回源字节 | 命中字节占比 |
|---|---:|---:|---:|
| [第三编包](../../docs/public/labs/math-ml/math-ml-v1.zip) | 1 / 2 | 6,147,220 | 1.21% |
| [检索实验包](../../docs/public/labs/application-retrieval/application-retrieval.zip) | 1 / 2 | 75,354 | 98.79% |

两次的总下行都是 6,222,574 字节。只有在这个简化假设里才直接用总下行减去回源字节算出命中字节。另一处算例用 1 Mbps 连续传一小时，共 450,000,000 字节，即 450 MB 或约 429.15 MiB。文件大小来自实物，命中安排和连续传输均为算术例。

## 三十秒能容下多少请求秒

监控篇八份译本的注释样例都给出 100 个连接、30 秒、632,450 次请求与 45.32 ms 延迟。韩文同一段只有工具表等内容，未找到同一组命令与计数。[条件复算](easy-vibe-ops-window-20261210.py)将取数行和[计算结果](easy-vibe-ops-window-20261210.json)分开保存。

1. 总数除以秒数约为每秒 21,081.67 次，能对上示例。
2. 假设所有计入的请求从开始到结束都在这 30 秒内，每条连接同时最多一个在途请求。逐条连接累加，占用上限为 100 × 30 = 3,000 请求秒。对应这批请求的原始算术平均时长至多约 4.7435 ms。
3. 若把显示的 45.32 ms 当成这批请求未经修正的均值，则需 28,662.634 请求秒，平均约 955.42 个在途。即使按显示精度放宽舍入边界也容不下。该冲突只针对上述解释，无法反推样例来自哪次运行。

再看工具本身。对照 [wrk 的连接数说明](https://github.com/wg/wrk#command-line-options)、[统计输出前的处理](https://github.com/wg/wrk/blob/master/src/wrk.c#L155-L161)和[直方图修正函数](https://github.com/wg/wrk/blob/master/src/stats.c#L29-L46)，满足条件时，打印延迟均值前会向直方图补计数。这里仅在 2026-12-10 定点查看主分支，原教程没有给出运行版本。用一个自编整数例说明影响。四个原始值 1、1、1、9 毫秒，间隔取 3 毫秒。按该规则补入一个 6，均值就从 3 变到 3.6 毫秒，实际请求仍只有四个。这个例子说明两个均值可以不同，无法据此断定原样例的差额都由修正造成。读者主线的[等待区间](../../docs/zh-cn/course/13-inference-deployment/benchmark.md#queue-area)用逐条时间戳核算，等待与在途要分别计量。

在项目根目录、保留固定快照的环境里复验。后两个脚本会重写同名 JSON。

```powershell
python -B -X utf8 research/reading/easy_vibe_ops_review.py
python -B -X utf8 research/reading/easy-vibe-ops-checks-20261210.py
python -B -X utf8 research/reading/easy-vibe-ops-window-20261210.py
```
