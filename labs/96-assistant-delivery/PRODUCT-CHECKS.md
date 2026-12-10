# 安装版产品检查：作者侧结果

> 2026-12-10。下文的版本、清单与各项检查保留当时记录。v9 开发候选调整了输入框计数和超限提示，发行文件以对应目录的 `archives.json` 为准。旧版结果不自动适用于新版。

2026-10-06。当前运行成员清单SHA为 `9b2c2d032dfec5c0f7708ba99d0f658cd16807466ebea69beed0dcb55d79a8ca`，46成员。v5的wheel为140092 B，SHA `021322f3684faa6a6bbf9747e30e14e498425f0dc194d85b3ffe59ddc7712063`。v6用于补齐安装说明及检查脚本的源码归档；是否可采用以v6归档检查和与这46成员逐字节相等的验证为准，不凭版本字符串相同推断。

下面是作者执行的产品输入。新venv是独立环境，不等于独立评审者。真正的模型、分词器、vLLM服务ABI和多平台运行不在本次实测范围内；模型调用数为0。

| 输入 | 实际证据 | 观察 |
|---|---|---|
| P01：脱离源码安装 | release-build-v5、distribution-v5、installed-serve-signal-v1 | 新暂存npm ci/build→sdist→wheel；46成员核验；新venv安装，源码目录之外运行doctor ready，实际console script可用 |
| P02：新问题CLI闭环 | distribution-v5/reader-results.json及commands.json | 作者验收时提供的新问题不在冻结core题包；核原文区间、保存/新进程重开/同回执/修订；另导入新卡片并实际命中 |
| P03：CLI与页面同任务 | installed-browser-v2 | 页面读到CLI实际attempt_id；同任务提交新的网页问题、保存；关写者、重启后CLI和页面都读回同一笔记 |
| P04：两视口键盘阅读 | installed-browser-v1及最新版installed-browser-v2 | 1440×1000、390×844；任务/问题/来源/历史/草稿/保存/人工审核；焦点可见、根无观察到的横向溢出；577 B原件在295 px容器中以方向键从0滚到80 |
| P05：坏Schema副本 | distribution-v5/damaged-copy.json | 独立复制wheel删去app.schema.json，在第二新venv安装；doctor/init报package_integrity，无源码补齐，无新工作库；完好包SHA不变 |
| P06：缺JS副本 | missing-js-final-v1 | 解出真实静态文件副本、删除被HTML引用的一个JS，隔离静态服务器实际返回404；显示“尚未就绪”，无提问/保存控件；原包未变。该静态故障服务器不冒充运行了应用API |
| P07：重启撤权 | installed-browser-v2/after-revoke.json及actions.jsonl | 关闭写者后由真实CLI撤销course范围，重启同端口；旧令牌401，旧尝试/笔记被遮盖。页面内同源HTTP原件探针也返回redacted及空原件，随后恢复原fetch并清除探针内存 |
| P08：页面取消与关闭 | installed-browser-v2/received-before-UI-cancel.json、UI-cancelled.json、final.json | 确认实际生成请求到达受控peer后，键盘激活页面取消；终态cancelled、4 B原答不完整、无草稿/新增笔记、server_cleanup仍unknown；本地进程和读取线程确认退出，浏览器/HTTP/调度器/peer正常关闭 |

普通成功生成检查与取消检查各发一次tokenize和一次generation请求。输入ID、usage和候选来自固定N01作者原件。慢响应控制只改变发送节奏：原件头不变，正文每200ms发送1 B；生产程序的时限、Schema、期望和原147文件没有为过关放宽。取消时接收4 B的记录是程序实查，不是模型性能结果。

网络子进程的ready/executable/prefix与父进程拥有的句柄记录相符，实际位于新venv；启动目录位于该环境site-packages。两个运行模式均没有调用源码运行环境的Python。所有worker记录都确认exit_confirmed与reader_threads_finished；只有自己启动的生成worker收到终止请求。

## 首次失败与修复

- 缺JS首轮missing-js-before-v1确实空白：body文本为空、app子节点0。入口现带有不依赖JS的“尚未就绪”提示，Vue成功挂载后才替换它；missing-js-after-v1和最终v5副本都复查通过。
- installed-browser-v1中未发送任何响应的peer先达到10秒量级的接收等待限制，尝试为backend_outcome_unknown。它没有测到页面取消，不能计作P08通过。原报告/截图保留，随后改用明确的慢正文控制，在确认请求到达后操作真实页面取消；没有改生产时限。
- 第一轮页面切换任务后仍保留旧问题、旧笔记标题/注释，断开连接后还保留生成模式。当前在任务切换、新尝试和断连边界清理相应编辑状态，重连默认原文摘录；已有保存记录不被删除。最新版以两组未保存标记实际复查清空，并验证保存后重开。历史/遮盖视图不再提示“下一步保存”，连接页标题的孤立换行也已修正。
- 第一轮手抄原件ID多了一个字符，HTTP探针403；这不是撤权证据。原调用保留，随后从实际JSON记录取得正确ID，第一轮与最终轮均测到200/redacted/空原件。探针只在页面内存借用当前同源请求头，未归档令牌或改变响应。

## 实际serve命令

installed-serve-signal-v1直接启动新环境的llm-study.exe serve，读取专用启动JSON后在内存持令牌。实际API状态与浏览器页面可用。工具PTY收到一次Ctrl+C后，子CLI退出0、stdout无额外内容、stderr空、端口关闭；最外层PowerShell工具会话返回1，不能将它改写为0。该观察使用自己的进程/控制台，不向其他进程发送信号。

## 采用与尚缺项

最新安装页会话158次浏览器命令、9截图；此前会话165次、12截图；另有3次静态缺资产检查和一次实际serve页面截图。每张图都经作者实际查看。对已验证数据与视口的结论不扩张为所有辅助技术、浏览器或数据规模的认证。

基础core/network/worker/state/frontend的112案例仍保留各自源码身份。此次Python运行模块、Schema和课程数据未改；安装版实际检查覆盖相关入口与网络worker，但不是把那112项全部重新跑在wheel上。所有原失败继续保留。安装说明、脚本和最终归档身份见后续接收记录。

独立代码/全章审阅、1514八节六题、书站接入/验证、1510–1512源码互链，以及全书其余方向、家族和阅读仍未完成。没有上传PyPI、没有公开半成品站点，主站本批未改正文/未构建。
