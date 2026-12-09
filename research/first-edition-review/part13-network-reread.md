# 找到哪个包，连上哪个服务

2026-12-10。第 202、1310、1311 节，Lab80 与 Lab81。正文和实验包先在 `11ea18f85` 做一轮普通构建，发现两个复制错误和一处窄屏遮挡。首轮修订为 `376398616`，随后在 `5f21f5457` 修正窄屏滚动定位。

## 安装记录与导入目标可以同时指向不同的位置

[第 202 节](../../docs/zh-cn/course/02-computer-python/python-install-environments.md)新增同名文件的定位脚本。[检查程序](./part02-packages.py)直接提取正文代码块，在两个含空格、中文路径的临时目录下各建一个环境。只给其中一个环境装包。两边均先跑原程序，再放入只有一行注释的 `cowsay.py`，最后给这个文件改名复查。

[实跑记录](./part02-packages.json)取自 Windows CPython 3.13.7、pip 25.2。安装用的 `cowsay-6.1-py3-none-any.whl` 来自 pip 缓存，对照 [PyPI 6.1 发布记录](https://pypi.org/pypi/cowsay/6.1/json)的 SHA-256 为 `274b1e6fc1b966d53976333eb90ac94cb07a450a700b455af9fbdf882244b30a`。上游元数据标作 GNU-GPL。仅在临时环境中调用，不分发 wheel、依赖或字符画。

| 安装了 6.1 | 有同名文件 | 在脚本所在目录定位 | 从父目录用同一解释器执行 `-c` | 运行原程序 |
| --- | --- | --- | --- | --- |
| 否 | 否 | 没找到 | 没找到 | ModuleNotFoundError |
| 否 | 是 | 本地文件 | 没找到 | AttributeError |
| 是 | 否 | 已安装的包 | 已安装的包 | 输出预定问候 |
| 是 | 是 | 本地文件 | 已安装的包 | AttributeError |

四格的 `pip check` 都通过。两次改名后都恢复到各自的初始结果。另在已安装、无同名文件的环境逐行执行正文最后四条 PowerShell 命令。未运行 macOS 和 Linux 的替换写法。核对范围为 [Python 搜索路径](https://docs.python.org/3.13/library/sys_path_init.html)的默认入口、[顶层名字定位](https://docs.python.org/3.13/library/importlib.html#checking-if-a-module-can-be-imported)、[安装位置](https://pip.pypa.io/en/stable/cli/pip_show/)和[依赖检查](https://pip.pypa.io/en/stable/cli/pip_check/)的对应说明。

## 收到结束标记后还要检查 HTTP 正文

[第 1310 节](../../docs/zh-cn/course/13-inference-deployment/model-service.md)把临时回环服务放在安装模型之前。旧 [Lab80 客户端](../../labs/80-model-service/client.py)曾在识别 `[DONE]` 后立刻退出循环，跳过 HTTP 的剩余读取。对照 [RFC 9112 第 8 节](https://www.rfc-editor.org/rfc/rfc9112.html#section-8)与[固定的 SSE 和 CPython 阅读记录](../reading/inference-service-client-reading.jsonl)，把读完响应与应用层终止分开。没有改写 SSE 丢弃未完成事件的规则。无长度、无分块的响应仍以正常关连接为界，此时不能从缺少的长度信息反推出丢失了多少数据。

[旧包校验记录](./part13-archives.json)保留原 SHA-256。以 `9c30f7456` 从 Git 取原包，和[新包清单](./part13-bundle.json)比较，变化仅为 START、Lab80 自述、客户端、原单测、探针和回环测试。新包 222,740 字节，38 个成员。原请求文件不变。新旧包使用同一组流测试，旧包在正文少一个字节、分块缺零长度结束块、结束后又有数据事件时均错误返回成功。新包正确报告接收失败，主动停读仍单列。

[两包复验](./part13-service.py)的 [Python 3.12.4](./part13-service-3.12.4.json) 和 [3.13.7](./part13-service-3.13.7.json) 两次记录各含 Lab80 的 19 项和 Lab81 的 8 项。每个版本另从解压目录用命令行执行五组回环请求。包括三个 200 但模型 ID 不符合预期、正确版本与空健康正文、只取一次指标，以及同一段文字的完整与截断两种返回。探针使用 0.29.0 和指定别名，依据[服务源码记录](../reading/inference-service-vllm-intake-reading.jsonl)及固定快照中 `instrumentator/basic.py` 与 `health.py` 的两个路由。指标分支只检查接收和非空文本。

[归档重放](./part13-service-replay.py)另取[上一轮 CPU 实跑](./part13-model-run.json)保存的 27 份正文。逐条核对旧记录的 SHA-256，用 Python 3.12.4 将其装进新构造的本机 HTTP 响应，检查新版客户端保存的正文、文字、终止原因、模型、ID 和用量。[53 次重放](./part13-service-replay.json)中有 24 次正常停止、2 次触及长度上限、1 次主动停读。另有 25 次故意不写零长度块和 1 次故意多报一个字节，均得到 `client_error`。取消记录只有前缀，不据此补写后文。旧临时目录已无原服务可执行文件和 GGUF，未重新推理，没有还原原始分块边界或时序。上述检查没有启动 vLLM、使用 GPU、测量模型质量或确认服务器回收。

## 从网页复制的命令还能写日志吗

第 1310 节服务命令和[第 1311 节](../../docs/zh-cn/course/13-inference-deployment/benchmark.md)采样命令各有一行以空格和 `> ` 开头。锁定的 VitePress 2.0.0-alpha.16 的 `copyCode.js` 会清除 Shell 行首的续行提示符。复制到的命令把日志文件名留作普通参数，丢掉了标准输出重定向。

[复制测试](./part13-copy.py)点网页按钮，用页面内替身接收剪贴板文本。仅在临时目录用 Git Bash 执行比对过的文本，把两个外部程序换成分别输出 out 和 err 的函数。[修订前](./part13-copy-before.json)替身的退出码仍是零，服务日志和显卡采样标准输出文件却都没有生成。这不能推断原程序遇到额外参数也会退出零。两处现用显式的 `1>`。[静态测试](../../tests/shell-copy.test.mjs)覆盖以上提示符模式、普通文本和目录中各页的 Shell 代码块。

## 阅读范围

[包管理九份译本](../reading/easy-vibe-packages-20261210.jsonl)逐篇核读 1,803 个非空行，另有 [627 行映射](../reading/easy-vibe-packages-20261210.json)。[端口余下七份译本](../reading/easy-vibe-ports-20261210.jsonl)逐篇核读 767 个非空行，另有 [381 行映射](../reading/easy-vibe-ports-20261210.json)。两组均按去掉行首尾空白后的完整行比对。端口的英文和繁中沿用 12 月 9 日记录。仅阅读组件标签、命令和说明。没有把操作、外链、技术验证或语言版本另算作原文通读。另核读[布局英文与繁中](../reading/easy-vibe-layout-a-20261210.jsonl)，英文 1,211 个非空行，繁中 722 个非空行单独阅读，489 行同号对齐。两种译文第 1295 行把乘法写成了拼接结果。[独立数值对照](../reading/easy-vibe-layout-a-20261210.json)显示，字符串 100 与数字 5 相乘仍得数值 500，相加才得字符串 1005。

固定文本 [4,206 个路径](../reading-audit-20261108/text-queue.json)中，1,287 个有带范围和笔记的通读记录，959 个有去重记录，952 个非教程，1,008 个缺精确匹配。待审队列中浏览器和前端一组为 112 个路径。

## 窄屏代码能看清，进度按钮也要能点到

第 202 节把诊断命令的上沿放到 900 像素高视口底端上方 90 像素处。[初版检查](./part13-copy-before.json)在宽度 320、360、390 和 768 像素时测到代码块与浮动按钮相交。将 [ReadingProgress.vue](../../docs/.vitepress/theme/components/ReadingProgress.vue) 放进小屏目录栏后，[中间版本](./part13-dock-first.json)看似没有相交，但 320 像素下按钮顶边到了视口上方 20,493 像素，无法点中。仅检查祖先、宽度和相交情况会漏报。

[粘滞定位条款](https://www.w3.org/TR/css-position-3/#sticky-pos)需要结合最近滚动区域理解。继承的样式同时给 html 和 body 设置横向隐藏。仅改 body 的试验中，打开侧栏时 VitePress 会切换 body 的溢出样式，按 Escape 将焦点交还目录按钮时页面又滚回顶部。对照[溢出传播规则](https://www.w3.org/TR/css-overflow-3/#overflow-propagation)，在不超过 959 像素时让根元素两轴可见，由 body 处理横向裁切，打开侧栏时保留原来的滚动锁。修改在[本站样式](../../docs/.vitepress/theme/style.css)中，原导入样式与许可保留。

小屏按钮放在目录和页内导航之间，右拖前进，左拖后退，停下仍显示百分数。大屏按钮保留在右下角，向上拖动前进。两种布局均可点击回顶。本次按 VitePress 2.0.0-alpha.16 的导航结构和断点处理，升级时要复查选择器、位置和焦点。

[修订后复测](./part13-copy-after.json)覆盖 320、360、390、768、959、960、1280 像素，并从大屏切回 320。按钮中心均能点到，未压住目录按钮、页内导航和选取的代码块。两条复制结果都逐字保留重定向，测试函数的标准输出和错误流按正文分别进入三个预定文件，重复执行未覆盖。[进度检查](./part13-progress.json)在 320、768、1280 像素从 40% 正向拖至 73%、55%、60%，分别反向拖回 40%。经“我的阅读”页再打开原文，滚动位置分别恢复至 9,345、5,759、6,237 像素。两种小屏同时检查页内导航和目录开关，按 Escape 后位置不变且焦点回到目录按钮。三组均用回车、空格、点击回顶，另用 360 像素模拟触摸轻点回顶。尚未在手机真机做触摸拖动或无障碍读屏核验。

## 成品检查和复跑

[本次普通构建](./part13-dock-build.json)与[581 项测试](./part13-dock-test.json)同取 `5f21f5457`。[成品对照](./part13-dock-render.json)共 509 个目录页，12,052 处中文站内正文链接，2,016 条来源记录。第 202、1310、1311 节分别有 35、16、13 个代码块，忽略首尾空白后逐一匹配。20,007 个公式标记已核结构，不代表逐式推导验收。245 页指向 148 个当前 ZIP，均从本机请求并比对源文件、成品和归档完整性。在 936 个 Markdown 和许可文档中检查 689 个包内相对引用，缺失为零。与本轮之前比较，只有第十三编推理实验包更改。上次分包预演仍为 `9175f21f5` 的旧站点，未验证新版分包、附件上传或线上访问。

[三组浏览器记录](./part13-dock-browser.json)分别搜索两处新增小节，点击对应链接，比对五段复制文本并取回实验包，各自匹配相同 SHA-256。索引有 9,130 个定位点，资源解码后 40,188,164 字节，本次本地传输的编码正文为 10,550,570 字节。320、360、1280 像素下，从操作搜索按钮前到指定结果可见，首个查询分别用时 4,694、4,086、3,990 毫秒，第二个查询分别用时 359、349、261 毫秒。两个查询词和页面不同，包含自动操作、加载、检索及同期机器负载。仅三次独立会话，不能据此归因或外推。首次搜索延迟与构建大分块警告仍需跟进。

复跑使用项目根目录、已锁定的项目依赖和本机 Python。只在 `.references/service-20261210/` 下准备前述已核验 wheel。下列脚本有断言，使用普通模式。第十三编归档复验还需要保留 Git 基线 `9c30f7456` 和旧 CPU 记录包。

```powershell
python -B -X utf8 research/first-edition-review/part02-packages.py
py -3.12-32 -B -X utf8 research/first-edition-review/part13-service.py
python -B -X utf8 research/first-edition-review/part13-service.py
py -3.12-32 -B -X utf8 research/first-edition-review/part13-service-replay.py
python -B -X utf8 research/reading/easy-vibe-packages-20261210.py
python -B -X utf8 research/reading/easy-vibe-layout-a-20261210.py
npm.cmd test
npm.cmd run build
```

成品复核只针对实际留存对应提交号和退出码的构建。按[本地预演说明](./pages-rehearsal.md)在 127.0.0.1 的 4267 端口运行普通构建预览。执行 `research/proof-pages-v1/` 内的 `check-search-index.mjs` 和 `check-production-math.py`，再给 `research/reader-archive-audit-v1/check-production.py` 传入 `docs/.vitepress/dist`。在本目录的 `part13-network-render.py` 复核。浏览器脚本第一个参数为本机 Playwright CLI 的 JS 文件路径，`part13-network-browser.py` 另加 `--dock`，`part13-copy.py` 后接 Git Bash 可执行文件路径与 `after`，`part13-progress.py` 无其他参数。历史输入或测试条件改变时应保留新证据及对应版本号。

[320 像素遮挡对照，修订前](../../output/playwright/part13-network/dock-before.png)与[修订后](../../output/playwright/part13-network/dock-after.png)均在同一段 PowerShell 代码处截取。另存的六张 locate 与 loopback 截图对应 `5f21f5457`，按 `part13-dock-browser.json` 验摘要。早期 `11ea18f85` 同名截图已在复测中被替换，早期结果以 `part13-network-browser.json` 的运行记录为准。脚本现将旧版复跑写到单独目录。
