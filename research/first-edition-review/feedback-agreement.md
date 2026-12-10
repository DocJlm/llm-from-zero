# 同得一分的两个助手，分别答错了谁

[第 1006 节](../../docs/zh-cn/course/10-finetuning/preferences-and-reward-models.md#feedback-and-agreement)沿用相同的题面，只换学生的猜测。全部题目中的受支持比例为 6/12。总是赞同会判对甲、判错乙，总是反对的结果恰好相反。按固定题意求值，两次都能给出正确判断。这个小例给出三种既定策略的结果，课堂上还可以要求每份回答解释为何分母是 12。史料与题面分开保存在[两篇产品复盘的笔记](../reading/openai-gpt4o-feedback-20261210.md)。

## 读者如何走到解答

在三个全新的浏览器会话里，从首页搜索“怎样查出助手在附和”，打开首条结果。核对了表中两位同学的问法，使用回车展开答案、空格收起答案。展开页尾来源列表，核查两篇文章的地址。再刷新同一锚点，检查标题可达、解答恢复初始折叠状态。浏览器首次检查在客户端导航完成前就读取行数，已改为等标题及第二行可见后读取。三次复跑均通过。[逐步结果](feedback-agreement.json)

| 模拟视口 | 页面外观 | 截图 |
| --- | --- | --- |
| 320 像素 | 深色，问题表按列换行，答案可用键盘打开 | [查看](../../output/playwright/feedback-agreement/pair-320.png) |
| 390 像素 | 浅色，表格、问句与折叠区顺序连贯 | [查看](../../output/playwright/feedback-agreement/pair-390.png) |
| 1280 像素 | 浅色，左栏课程导航、右栏小节与正文同时可见 | [查看](../../output/playwright/feedback-agreement/pair-1280.png) |

每种宽度另查 16、19、22 像素正文字号，页面宽度与视口相等。截图和操作均来自本地浏览器模拟。

## 整站验证范围

- [普通构建](feedback-agreement-build.json)与 [618 项测试](feedback-agreement-test.json)使用提交 `6430d15c6` 的站点输入。
- [搜索](feedback-agreement-index.json)核到 174 个索引分组、9,155 个目标，459 条查询的按需结果与完整索引一致。新增两条查询均将本节排在第一。
- [渲染和入口检查](feedback-agreement-render.json)覆盖 509 个目录页、12,102 处正文内链、9,362 处带片段目标、2,020 条来源记录和 20,030 处公式。另沿实际下载链接核 148 个 ZIP。构建保留大分块提示。
- 本轮采用本地普通构建。上次[分包预演](bind-result-rehearsal.md)对应第 1511 节更新后的版本。发布批次须覆盖第 1006 节的新站点输入，并继续处理[已有语音的分发依据](huihui-distribution.md)。

复跑普通构建可使用 `search-status-build.py test feedback-agreement` 和 `search-status-build.py build feedback-agreement`，两条均在项目根目录通过 Python 执行，脚本位于 `research/first-edition-review/`。本地预览使用项目 `preview.config.mjs` 和 4267 端口。按[上次普通版复验步骤](bind-result.md)刷新公式、归档和搜索回执，然后运行 `split-ties-index.mjs feedback-agreement`、`feedback-agreement.py <Playwright CLI 的 JS 入口>` 和 `feedback-agreement-render.py`。完成本次核对后已关闭预览。
