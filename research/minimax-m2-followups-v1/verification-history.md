# 本批运行与修正历史

所有事实均限定到本批固定源、解释器和文件；不覆盖失败、不重复运行未知状态的进程。

1. 原准备脚本要求批目录不存在，但acquire.py已先创建在该目录，断言失败。仅修改本方准备条件，改为start.json/before不存在、父提交固定、已有跟踪改动为空；准备成功。第一次壳命令在准备失败后仍完成了下载，下载文件保留，未重复覆盖。
2. 探索导入bs4报ModuleNotFoundError，没有安装依赖；改用Python标准库HTMLParser抽取article正文、链接和媒体标签。提取状态不等阅读状态。
3. 固定资源分批取得，记录每份HTTP/URL/bytes/SHA，109份均200。会话61772、31761已取得退出0；未下载权重。第一次差异比较使用dict.get不能分辨缺失和显式null，reconcile.py补字段存在性审计，原comparison记录保留。
4. check-contracts.py启动一次，句柄64917；最后一次reconcile/许可读取/合同poll的组合输出整体因上下文限制不可见。恢复时source-reconciliation.json和contract-check-v1/results.json均已完整落盘；再次poll该句柄返回Unknown process id。没有重启检查，也没有将不可见的最终退出码写为0。结果在全部48例断言通过后才写出，passed/34渲染/14拒绝与每份输出SHA另行检查。当前无此待运行句柄。
5. 上述输出未见的M2.1 LICENSE、M2.5 LICENSE-CODE、PythonUnpack节重新单独读取；HF-Git README和剩余归一化指南差异完整读取。源内容只作资料，不执行其中安装命令、工具动作或产品提示词。
6. 38静态图中实际打开35，2透明背景图黑色标签不可完整辨认，保留partial状态；3宣传首图未看。另看HF可读总览与邻接表，不把这一补读变成透明图完整阅读。深浅检索图发现实质分数差异，均按原样记账。
7. 原创check-arithmetic.py一次运行退出0。Fraction精确分布与64开发/1024含测试赋值参考通过；结果只写本批JSON，不生成训练日志。record-reading.py一次成功，把历史pending标签保留在原下载/抽取记录，最终阅读状态单独落盘。
8. 研究候选和实验设计结构/本地链接、所有本批Python AST、来源与运行结果SHA、575旧缓存、维护保护和允许改动范围由finalize.py核查。docs/labs/tests未修改，所以不重复网站构建/浏览器或全测试；前批本地验收不冒充本批新验收。

本批无完整模型前向/训练/分词器/BPE/付费API/工具执行/后端安装/GPU/DDP/新代理。仍需便携实验实现、正式集成与整书完整验收；不得标Goal complete或提前公开仓库/Pages。
