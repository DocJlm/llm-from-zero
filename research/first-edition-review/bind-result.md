# 查到 T04，下一步凭什么会读 T04

2026-12-10。[第 1511 节的三行对照](../../docs/zh-cn/course/15-applications/agent-control-loop.md#bind-result)与[改一个字段的练习](../../docs/zh-cn/course/15-applications/agent-control-loop.md#bind-replay)使用本书 Lab93 的固定策略。W01 找到 T01，W02 找到 T04，W03 没有候选。观察两次读取能发现编号写死的问题，却检验不了版本是否写死。前两条都只涉及 v1。

## 为什么改第二次决策的输入

在 [W02 消息](../../labs/93-agent-control/results/reference-v1/runs/W02/requests/d02.json)里，第一步已接受的观察进入了第二步。若直接修改[保存的提议](../../labs/93-agent-control/results/reference-v1/runs/W02/raw/d02.txt)，只会改变对照答案。[复核脚本](bind-result-data.py)从临时目录中的[实验包](../../docs/public/labs/assistant-workbook/assistant-workbook.zip)读取实际策略，核 W01 至 W03 的第二次提议和已保存原件逐字节相同，再分别执行正文代码和仅改编号的变体。

| 给策略的观察 | 单独查表用的角色 | 提议参数 | 查表结果 |
|---|---|---|---|
| W02 原样 | learner | T04 / v1 | 取得丙组记录 |
| 只改编号 | learner | T01 / v1 | 取得甲组记录 |
| 只改版本 | learner | T04 / v2 | 不可用 |
| 编号与版本都改 | learner | T01 / v2 | 不可用 |
| W02 原样 | visitor | T04 / v1 | 不可用 |

[运行记录](bind-result-data.json)逐项区分了三个问题。

1. 两个字段都跟着变，说明这些输入下策略确实把指定值放入提议。重新从磁盘读得到原来的 T04 / v1。
2. 工具能否读到这份记录另查。表中最后三项都只返回 `unavailable`，内部诊断分别为版本不符、版本不符、没有权限。读者脚本只生成提议，维护脚本才另行调用读取函数。
3. 改成 T01 后确实读到了文本，但甲组资料不能代答丙组。测试刻意跳过控制器，直接将内存副本交给策略，用它检查字段依赖。没有让应用接受一条伪造观察，也没有用这些变体评价模型能力。visitor 只用于单独查表。

## 从 ZIP 重跑与历史差异

[清单](part15-control-bundle.json)与 `b870c50e0` 对照，943 个成员路径完全相同，只有第 1511 节的 Markdown 内容改变。Lab93 源码、参考结果、Lab96 v9 的 wheel 与源码包均未改。复核脚本逐项验证散列再解包。本次用 Python 3.13.7、jsonschema 4.26.0，重跑原七组测试、67 个作者场景和 3 个固定工作流，另核 20 组异常输入诊断。

- 对照 `results/reference-v1/report.json` 列出的文件。567 个文件逐字节相同。70 份 `run.json` 分别剔除顶层实际耗时 `wall_seconds` 后比较 JSON，其余内容一致。报告本身另核输入冻结身份、运行范围、分组计数、作者判读汇总与异常诊断。运行时间没有用于模型计时。
- 逐文件初查还发现两份随运行保存的代码目录文件与今天不同。早期结果的 `code/README.md` 在 `be09256b1` 时已与同次提交的实验根目录 README 不同，核验基准改为该提交的实际快照路径。现版比快照多课程与入口链接、计时和计数口径说明两段。`code/test_controller.py` 多了创建诊断目录的一行，对应 `23684571e`。已核两份旧快照、两份现版及具体改动。未用现版回填旧文件。

没有调用模型、分词器、网页工具或云 GPU。此前独立审阅未覆盖这次新增练习。

## 本地网页核对

[测试](bind-result-test.json)和[普通构建](bind-result-build.json)输入 `56e52e793`，618 项通过，无失败或跳过。构建仍提示存在大分块。[成品核验](bind-result-render.json)包含 509 个目录页、正文区 12,100 处中文站内链接、2,018 条来源记录、20,030 处静态数学公式。未逐条复访外链。首次下载检查尚未结束时关闭了预览，连接失败，重开预览后从头检查 148 个 ZIP 和包内 689 处相对引用通过。与上一批下载回执相比只有当前实验包的字节数与散列改变。

[本地搜索](bind-result-index.json)有 9,154 个目标、177 个分组，457 条查询通过。三个新增检索词“查到哪条就读哪条”“只改候选版本”“follow_record.py”都在第一位命中相应标题。

[浏览器记录](bind-result.json)对应 [320 深色](../../output/playwright/bind-result/records-320.png)、[390 浅色](../../output/playwright/bind-result/records-390.png) 和 [1280 浅色](../../output/playwright/bind-result/records-1280.png)。逐张查看表格，窄屏换行后仍看得到编号、版本和无匹配分支。各在 16 至 22 像素正文字号下量尺寸，21 组整页与表格均无需横滑。代码框在两档窄屏可横滑到最右，输出在 320 宽时需横滑 33 像素。检查了标题落点、复制按钮给出的文本和实际下载文件。复制时忽略末尾空白，未写系统剪贴板。

预览已关闭。没有复跑 428 页浏览器巡检、真机或公网测试。上次[本地分包预演](joint-evidence-rehearsal.md)早于本次正文与实验包变化，发布前要按更新输入重做。

## 如何复验

在保留 Git 历史的核验副本根目录执行。脚本会写入同名检查回执。第一条用本轮已有的 Lab93 环境，站点依赖沿用项目锁文件。普通构建输入不应有未提交改动。

```powershell
$review = 'research/first-edition-review'
.venv-dense/Scripts/python.exe -B -X utf8 "$review/bind-result-data.py"
python -B -X utf8 "$review/search-status-build.py" test bind-result
python -B -X utf8 "$review/search-status-build.py" build bind-result
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
```

另开终端，把 `$cli` 设为本地 Playwright CLI 的 JavaScript 入口。以下命令均成功后再关预览。

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs bind-result
python -B -X utf8 research/first-edition-review/bind-result.py $cli
python -B -X utf8 research/first-edition-review/bind-result-render.py
```
