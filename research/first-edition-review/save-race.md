# 第 1514 节 · 两个窗口都读到了修订 1

2026-12-10。[对照表](../../docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md#two-editors)和[可运行脚本](../../docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md#save-replay)沿用 Lab96 原有保存规则。甲乙代表同一个本地读者的两次编辑。正文按指定顺序执行，另外在维护检查里让两个线程都读完修订 1 再同时放行，分别测试业务方法和本地 HTTP 接口。两个客户端使用同一服务的本次连接凭据。未模拟多个账户。

## 先认清手里是哪一份包

[第十五编读者包](../../docs/public/labs/assistant-workbook/assistant-workbook.zip)为 1,602,017 字节，对照[包清单](part15-control-bundle.json)核过全部 943 个成员。安装件在包内的 `assistant-workbook/dist/`，对应 `release-build-v8`，SHA-256 为 `3605b194834fe1e796a66d3fca930b5cb2014dce2d28ff8f5bda5a59085c7d4b`。较早的[单独 CLI 记录](part15-installed-assistant.json)用的是 v7，文件名相同，摘要不同。

两条检查各自从读者包取出 wheel，离线安装到临时目录并校验包内清单的 46 个文件，15 个 Python 模块与仓库同名源文件逐字节一致。Python 3.13.7、SQLite 3.50.4、jsonschema 4.26.0。依赖来自已有环境，安装 wheel 时未获取第三方依赖。一次前置试跑过早退出临时目录导致模块找不到，修复试跑脚本缩进后验证通过。正式脚本中安装、加载和运行都在临时目录存续期内。

## 哪些请求会多写一版

[业务层脚本](save-race-data.py)直接从正文抽取 Python。原例和只替换请求顺序的变体分别在新解释器运行，[实际输出](save-race-data.json)最后一行是 `2 先查原回执` 和 `2 补记修订号`。这两段按序执行，没有故意断网。接下来每组单独建库，用摘录模式回答一个问题，先保存“初稿”作为修订 1。

| 两边都读完修订 1 才放行 | 直接调用，按甲乙排列 | [HTTP 实测](save-race-http.json)，按甲乙排列 | 数据库结果 |
|---|---|---|---|
| 同编号，同内容 | 两份完全相同的成功回执 | 200、200，回执相同 | 只新增修订 2 |
| 同编号，不同内容 | 成功、操作冲突 | 200、409，后者为 operation_conflict | 只留下甲的改动 |
| 不同编号，不同内容 | 修订冲突、成功 | 200、409，后者为 revision_conflict | 直接调用留下乙的改动，HTTP 留下甲的改动 |

表里按请求身份排列，未测到达先后或处理耗时。屏障保证两个客户端都先见过旧版本，具体调度顺序可变，复跑时应核对结果集合与实际获准的请求。不能据这个结果预测下次谁先写入。[HTTP 脚本](save-race-http.py)的两个客户端各自通过回环连接读和写，使用发行包原有的 HTTP 服务、任务队列和数据库，未替换服务端读写函数。

[保存入口](../../labs/96-assistant-delivery/src/llm_study_assistant/runtime.py)先查旧操作，核对请求摘要与当前范围。新操作还会检查写入许可、任务、草稿和资料状态，再核对笔记修订。[写事务](../../labs/96-assistant-delivery/src/llm_study_assistant/store.py)在一个持写锁的进程内依次办理。关闭相应 Runtime 后另开 SQLite 只读连接，核对完整性、外键、笔记指针、各修订、保存回执、请求及结果的摘要。两条检查共六组，竞争过后每组都只有初稿与一份更新。失败操作没有凭空增加一条成功记录。

## 回执存在，当前还能读吗

- 保留资料访问、关闭笔记写入。查原回执和原样重试仍能取得相同回执，新保存返回 `note_write_forbidden`。HTTP 分别为 200、200、403。
- 允许写入、移除可访问资料集合。原回执、原样重试和新保存都返回 `source_forbidden`。HTTP 的这三项及原文读取都是 403。读取笔记本身仍可返回 200，但可见性为 `redacted`，笔记值为空。
- 恢复资料访问。业务层测试显式保存合并后的新注释，得到修订 3，再重试修订 2 对应的旧请求仍返回原回执。HTTP 组保留修订 2，重开服务后拿旧连接令牌查询得到 401，使用新令牌可以读回原回执，任务仍只有一次尝试。

权限由测试程序通过可信业务入口修改。HTTP 服务与调度线程均已关闭，未记录连接令牌。重开工作库或重开服务都在原 Python 进程中。没有模拟系统断电、远端失败、浏览器多标签写入、分布式写入或模型推理。

## 教材页面复查

[四列版](save-race-before.json)来自普通构建 `b7097ceef`，留档提交 `a15e08a1d`。在 320 像素的视口下，读者只能先看[请求一侧](../../output/playwright/save-race/start-320.png)，再滑到[结果一侧](../../output/playwright/save-race/end-320.png)。两列版把窗口、操作编号和注释放到同一格，把错误代码移至解释段。比较两个构建时使用同一浏览器及同一主题组合。

| 模拟视口 | 可用宽度 | 四列版表格滚动宽度 | 两列版表格滚动宽度 |
|---|---:|---:|---:|
| [320 暗色](../../output/playwright/save-race/pair-320.png) | 272 | 401 | 272 |
| [360 亮色](../../output/playwright/save-race/pair-360.png) | 312 | 401 | 312 |
| [1280 亮色](../../output/playwright/save-race/pair-1280.png) | 576 | 576 | 576 |

[新版浏览器记录](save-race.json)覆盖三个视口、16 至 22 px 七档正文字号。检查两条站内定位链接、四行数据、代码块、复制按钮传给剪贴板接口的文本和三个下载件。只捕获页面发出的复制文本，没有改写桌面剪贴板。长代码仍能在代码框内横向滚动，页面本身没有横向溢出。新旧共八张表格截图已逐张查看。

[两列版普通构建](save-race-build.json)输入 `92b982d32`，保留大分块提示。[618 项测试](save-race-test.json)通过。[全站核对](save-race-render.json)含 509 个目录页、12,089 处正文区中文内链、2,018 条来源记录、20,030 个静态公式、9,146 个搜索目标和 148 个 ZIP。全量与按需搜索的 [446 条查询](save-race-index.json)结果一致，两条新查询均将预定小节排第一。公式逐页对照静态输出与模块标记，未重跑 428 页的浏览器巡检。没有做真机、公网或外部来源时效验收。

## 复跑

从项目根目录运行。下列命令会刷新当前版本的证据。要复现表中构建，需使用对应版本的站点输入，保留四列版的原始证据。Python 环境需具备本项目的检查依赖，安装包复核用带 jsonschema 4.26.0 和 pip 的隔离环境。站点预览就绪后在另一终端运行第二组命令，`$cli` 为 Playwright CLI 的 JavaScript 入口，最后关闭预览。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -I research/first-edition-review/save-race-data.py
.\.venv\Scripts\python.exe -B -X utf8 research/first-edition-review/save-race-http.py
python -B -X utf8 research/first-edition-review/search-status-build.py test save-race
python -B -X utf8 research/first-edition-review/search-status-build.py build save-race
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
```

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs save-race
python -B -X utf8 research/first-edition-review/save-race.py $cli
python -B -X utf8 research/first-edition-review/save-race-render.py
```

另见[认证与并发的阅读记录](../reading/easy-vibe-auth-concurrency-20261210.md)和[繁体三篇的阅读与差异范围](../reading/easy-vibe-backend-tw-20261210.jsonl)。
