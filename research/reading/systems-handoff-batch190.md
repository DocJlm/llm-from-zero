# 系统/应用研究交接：第190批

2026-09-20。完整首版、全媒体审校仍未完成；不发布、不运行上游、不调用付费模型。

## 本轮实际完成

181–185：剩余14个GPU执行场景逐段源码全文读，加5份对应作者测量CSV；178–185发现的41份扩展格式直接教学候选（Vue/Java/配置/Cypher）已处理。数学演示、执行场景与真实硬件结果分别记录，未渲染上游Vue或执行GPU。补充队列零只代表这41项，不能当全语料完成。

186–189：unlock-deepseek固定快照33图片全有角色记录，31个静态PNG实际逐图看（30教学+1封面）再加logo实际看1个，总32个实际看；1-1-03与已看1-1-06下载字节相同，明确重复映射。不存在未播放媒体文件于本仓库母集，但外部论文/视频不继承为已读。核心发现：

- 专家按词类命名的图缺少统计依据，不把学科职责当预设；DeepSeekMoE消融PIQA柱非严格随粒度单调提高。
- MCTS图2-2-07绿色分支将67/83当各位和8质数，整数枚举只有17/53/71；只能认定示意分支错误，原论文图注尚未核。
- 图2-2-14的策略样本末节点s3,3与前后正确路径s3,2不一致；2-2-16右下A4被标v_A3=1。
- 图2-2-18首个ReSTEM三分项30.84/26.77/21.05算术均值26.22，截图写17.22；未核原文/加权定义，不把它直接解释为论文结论错误。

190：hello-gpu第2/3章13PNG逐个完整看，另完整读第3章8行CSV。12张概念图配正文绑定href上下文，1张实验汇总图即使没有字面引用也保留教学角色。图像有用处在于：线程/硬件核心、block/lane索引、缓存/LDS、驻留/就绪、实际事务/示意分桶、WMMA形状等边界明确。没有把3进程作者结果当本项目实测。chapter3-labs的branch面板不在同目录当前CSV8行里，证据缺口保留。

已读PNG通过JS静态import链接，原媒体引用解析只搜Markdown/img标签漏掉该路径，现审计加入静态asset import，仍不宣称覆盖动态URL/复杂绑定。正文WebP无固定Git文件时，package.json 1–15行明确build-images前置入口；这里只核入口，没有执行转换，不能把未下载衍生WebP直接判损坏。

## 当前计数

固定母集 6060 路径；下载 3248，SHA失败0；批记录 3193，加39短稿共 3232 记录路径；独立完整教程仍 602。full_text_read 2285 包括源码/配置/图片，不是教程篇数。未记录 2828。

媒体 2579，无逐文件记录 2455（2443图片+12音视频）；其中至少 1379 被独立正文引用。新上下文分类 46 项，分类计数 {"teaching_dependency_diagram": 35, "duplicate_resource": 1, "teaching_dependency_table": 7, "decorative_or_cover_no_additional_teaching": 2, "context_classification_pending": 2533, "teaching_dependency_chart": 1}。其余维持context_classification_pending，不按后缀批量排除；已有早期78媒体记录仍以原read_scope为准，不自动获得本轮角色审核。

## 文件与后续

- systems-batch181–190*.jsonl：逐文件已读记录。
- systems-media-context-batch186–190.jsonl：正文范围/语义角色/实际静态查看范围。
- systems-media-context-coverage.jsonl、systems-media-context-summary.json：全2579媒体母集的分类完成/待分类状态。
- systems-corpus-coverage-audit.jsonl、systems-corpus-audit-summary.json：最新母集审计；旧systems-corpus-coverage-audit.md的180批表保留历史值，不能拿作当前计数。
- systems-gpu-matmul-rmsnorm-arithmetic.json、systems-gpu-memory-address-example.json、systems-mcts-image-arithmetic-check.json：真正执行的独立小计算。

继续hello-gpu关键教学/测量图、zero-to-sglang推理系统图、RAG/Agent原理图；随后按正文操作依赖核对界面截图，不扩展外部服务审计。需继续处理动画/音视频/Notebook富输出逐项与早期记录的交叉核对。13image/png、200text/html、8JS输出只结构枚举，未因此自动看过或排除。保留9上游残稿、39短提纲、2损坏Notebook格式、3遮挡截图、外部未固定资料等原清单。
