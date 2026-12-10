# 第 501 与 1514 节的标题长度复核

2026-12-10。把 [501 的四行输出](../../docs/zh-cn/course/05-text-language/unicode-and-utf8.md#utf16-units)和 [1514 的笔记操作](../../docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md#title-budget)连起来。读者可以先算 159 个“学”再加 🙂 要占多少码元，再检验最后一个符号能否保存。

## 一次输入丢了多少

[原包检查](text-limits-before.json)在 390 像素的浏览器窗口里让输入框获得焦点，用键盘输入接口送入整段字符串。输入 160 个普通汉字，任务框留下 160 个。输入 160 个 🙂，任务名和笔记标题都只留下 80 个。输入 2000 个 🙂，注释只留下 1000 个。问题框在 1024 个 🙂 时完整保留。另用业务方法成功创建含 160 个 🙂 的任务。旧版检查没有把截短的笔记存进库。

浏览器的 [maxlength](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Attributes/maxlength) 数 UTF-16 码元。[Unicode 编码说明](https://www.unicode.org/faq/utf_bom.html)解释了为什么这个表情占两个码元。v9 [界面源码](../../labs/96-assistant-delivery/ui/src/StudyAssistant.vue)保留用户输入，按[字符串迭代器](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/String/Symbol.iterator)统计码点。任务名和笔记标题先去掉首尾空白。多写一个码点时显示差额、标记输入无效并停用按钮，提交处理也检查上限。先检查再建立保存请求，便于删改后正常提交。组合重音和连接符各自也计数。

| 检查 | 实际覆盖 |
|---|---|
| [六种输入](text-limits.json) | 任务名、问题、笔记标题、注释、单项审核理由、无主张说明。320、390、1280 三种宽度，每种输入各六组，共 108 次。核对框内原文、提示、按钮，超限还直接请求表单提交，未多发 POST。 |
| [关闭后再读](text-limits.py) | 每种宽度各建一个工作库。重开后核原文及 SQLite 完整性。复制实际请求，多加一个码点交给对应 schema，六项都被拒绝。两种审核用作者自编回放材料，只查表单和存储。 |
| [按正文修改](text-limits-replay.json) | 在 320 宽页面上先保存练习笔记，再改标题。159 个学加 🙂 为 160 码点、161 码元。追加“甲”时停用保存，按退格键恢复。第二次保存末尾为 🙂。改用 e 和组合重音时超限，换成预组字符 é 后可保存。重开库核对三次修订原文。 |
| [旧练习复测](text-limits-replay.py) | 重跑第 501 节代码、第 1514 节四次保存的原序与变体。沿用[业务方法](save-race-data.py)和[本地 HTTP](save-race-http.py)的三组双线程竞争，原样重试、同号改内容、不同操作争同一修订，各自的返回状态集合与 v8 对上。未限定胜方。 |

输入自动化用 Chrome 158.0.8127.108，使用模拟视口。未手动粘贴到系统剪贴板，未覆盖输入法组合过程、浏览器多窗口竞争、断电和断网。未调用生成模型、外部模型服务或云 GPU。不能从表单计数推断分词结果或回答质量。

## 读者取得的是哪一版

[发行记录](../../labs/96-assistant-delivery/results/release-build-v9/report.json)保存从源码归档构建的 v9。开发版号仍为 `0.1.0.dev1`，与旧包同名。建议把[读者包](../../docs/public/labs/assistant-workbook/assistant-workbook.zip)解压到新目录，用新的虚拟环境安装。核对 [ZIP 清单](part15-control-bundle.json)中的 SHA-256。相比 `65dbd9291` 的 943 个成员，变化仅在 `START.txt`、wheel 和源码归档。发行件浏览器测试用本地保留的同字节 wheel。程序文件清单中网页以外的 42 项未变，原始材料和许可随包保留。

[隔离安装摘要](text-limits-distribution.json)来自两套独立虚拟环境。P01 检查命令入口及 doctor，P02 用作者新问题核对保存、重开、回执和来源位置，P05 装入单独移除 schema 的副本。副本的 doctor 与 init 检出 `package_integrity`，原件没有改动。原始过程文件含绝对路径，仅保存在本地，入库的是摘要及校验值。P03、P04、P06、P07、P08 没有在本批按原产品检查表逐项复跑。另行执行的浏览器脚本有各自范围。

## 本地站点

四列版构建输入为 `3c16a0870`，回执保留在 `9b9167852` 的 `text-limits-pages.json`。320 和 390 像素视口下，表格滚动宽度 401 像素，后面的数字需要横滑才能看到。两列版把每行结果按程序输出顺序排列。[页面复测](text-limits-pages.json)对照旧表拆回四个单元，逐行与实跑数字比对。在 320、390 和 1280 三种模拟宽度逐个检查 16 至 22 像素字号，21 组均无需横滑表格。代码块可以内部滚动到末尾，页面未横向溢出。另查两节正文互链、代码原文、下载文件和哈希。查看三种宽度的前后截图，包括[320 初版](../../output/playwright/text-limits/table-320.png)和[320 修改后](../../output/playwright/text-limits/compact-320.png)。

[两列版构建](text-limits-build.json)输入 `68ed69684`，[测试](text-limits-test.json)通过 618 项。[静态输出](text-limits-render.json)含 509 个目录页、12,093 处正文区中文内链、2,018 条来源记录、20,030 个公式、9,148 个搜索目标和 148 个 ZIP。核对公式静态内容及模块标记，没有重跑 428 页浏览器巡检。来源记录只核站内展示，没有逐项联网核时效。[448 条搜索](text-limits-index.json)在全量与按需方式下对照，两条新查询均将目标锚点排在第一位。保留大分块提示。未做真机、公网和部署验收。

## 复跑步骤

从仓库根目录执行。需要项目的站点依赖、Chrome、Playwright、带 pip 与 jsonschema 4.26.0 的 Python 环境。将 `$pw` 设为 Playwright 模块路径，`$cli` 设为 Playwright CLI 的 JavaScript 入口。复跑会刷新同名回执，建议使用独立检出。历史构建输入和旧检查脚本见对应提交。汇总脚本还需读取本地 Git 中的初测记录。

```powershell
$review = 'research/first-edition-review'
$py = '.\.venv\Scripts\python.exe'
& $py -B -X utf8 "$review/text-limits-before.py" $pw
& $py -B -X utf8 "$review/text-limits.py" $pw
& $py -B -X utf8 "$review/text-limits-replay.py" $pw
python -B -X utf8 "$review/search-status-build.py" test text-limits
python -B -X utf8 "$review/search-status-build.py" build text-limits
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
```

预览就绪后在另一个终端运行下列检查，结束后关闭预览。安装检查另用 [run_distribution.py](../../labs/96-assistant-delivery/tests/run_distribution.py) 的 `--wheel` 指向 v9 发行件，`--out` 指向新的临时目录。此次构建、安装使用已备好的离线依赖。

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs text-limits
python -B -X utf8 research/first-edition-review/text-limits-pages.py $cli
python -B -X utf8 research/first-edition-review/text-limits-render.py
```
