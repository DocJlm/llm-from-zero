# 差一道，读者能不能看出两次的区别

2026-12-12。接续[答对题数的精度检查](one-short.md)。这次核的是[第 204 节](../../docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md#把功能保存为-practice-tools-py)、[Lab04 的门槛实验](../../docs/zh-cn/labs/practice-audit.md#one-short)和入门下载包能否给出一致的结果。

## 先看用户要找的数

两次报告的 `accuracy` 都显示 0.8。第一次达标 0 次，多答对一道后达标 1 次。此前把两个长整数放在表里。[首轮实测](one-short-before.json)发现 320 像素宽时必须横滑才能读到最后一列。正文现在保留完整的输入数字，折叠答案只列差别。

第二次试排在 320 宽、22 像素字号下，“1”和“次”分到了两行。这个中间版 `7b744dd84` 的普通构建完成，发现问题后停止了当时的本地分包。将列名写在两行上方，每行只保留条件和计数。以下检查使用最终改动 `bf32589dc`。

- [普通版](rate-lines-ordinary-reader.json)与[本地分包](rate-lines-staged-reader.json)分别在宽度 320、390、1280 下搜索省略标点的题名，键盘跳转到标题，打开核对答案，去函数章节再点回练习。16、19、22 像素三档字号均逐项量了折叠标题、内容和列表。每条计数都留在一行，未向右溢出。保留原始命令和 JSONL 行的代码块可以水平滚动。
- 在两版宽度 390 的浏览器中实际下载 ZIP，按[文件清单](../starter-downloads-v1/replay.json)比对全部 21 件。用[执行脚本](one-short-cases.py)从正文取出命令和输入，解压运行两次，复查 12 个 Lab04 测试。分别得到达标次数 0、1。第一次没有因为显示比例舍入而多计一次。
- 在四条默认记录中，每次选一条，从第一题后到末题前逐个位置切开。对于每个位置，枚举前段所有可行答对数，后段用总答对数减掉它。两个非空段都不能答对超过自己的总题数。得到 110 种情况。新包运行结果、整数交叉相乘和[之前固定的 110 种拆法](record-weights-cases.json)逐项一致。当前包按新摘要检查，沿用旧记录中的输入与期望，未沿用旧包的摘要。两版网页控件都逐次检查两段题数、状态、总答对比例、达标次数、逐条比例均值和重置动作。64 种拆法达标两次，46 种达标三次，合计始终为 28/40。

## 导航、续读和搜索

[收藏与续读测试](rate-lines-positions.py)在 360、1280 宽度下分别收藏两篇，定位到新写的两段正文，在阅读页确认进度并移除收藏。再从最近阅读与带查询参数的地址返回，检查原来的段落和位置。保留[普通版结果](rate-lines-ordinary-positions.json)和[分包结果](rate-lines-staged-positions.json)。本次 16 次返回都命中原段，记录的最大位置偏差是 0 像素。

[静态核对](rate-lines.py)逐页对回目录、正文链接、锚点、折叠内容、公式和图像摘要。两版各有 546 个目录页、12945 条本地正文链接和 20581 个公式。与[上一轮中文检索核验](han-titles.md)相比，新增两条跨页链接、新标题自身的锚点和一个行内公式。公式检查覆盖渲染结构和顺序。[普通页面](rate-lines-ordinary-static.json)和[分包页面](rate-lines-staged-static.json)一致。

[查询对照](rate-lines-search.mjs)重放先前的 666 次检索，再加新标题的部分文字与完整标题。用网站的搜索加载器按需读取本地搜索数据，核实本轮实际打开的文件摘要与完整性标记。对每次搜索比较命中页面与锚点的集合，并单查前 16 位顺序。668 次的结果集合及前 16 位次序在两个版本中全部一致。其中问号、纯空格和虚构字符串沿用先前的无结果对照。两条新增查询均只返回这道练习。 [检索结果](rate-lines-search.json)

## 怎样复核

- [构建记录](rate-lines-build.json)、[618 项测试](rate-lines-test.json)、[本地分包清单摘要](rate-lines-stage.json)都对应 `bf32589dc`。构建仍提示部分文件压缩后超过 500 kB。[184 个 ZIP 的普通预览检查](../reader-archive-audit-v1/production-downloads.json)已按链接复跑，含包内 Markdown 及许可文件中的 768 处相对引用。未上传，也未把本地预览记作正式线上检查。
- 只核现有记录，在仓库根运行 `python -B -X utf8 research/first-edition-review/rate-lines-verify.py`。可对照[汇总](rate-lines-verified.json)。重算数值反例另运行 `python -B -X utf8 research/first-edition-review/one-short-cases.py`。
- 复跑页面检查时用对应的源树和独立工作副本。`LLM_BOOK_REVIEW_DIR` 指向含 `normal` 和单个 `pages-*` 分包目录的绝对路径。分别为两版提供本地预览。`rate-lines.py` 以 `ordinary` 或 `staged` 为参数运行静态检查，再附加端口和 Playwright CLI 路径运行[浏览器脚本](rate-lines.js)。`rate-lines-positions.py` 用相同三个参数运行续读检查。`rate-lines-search.mjs` 接受分包目录路径。重新构建的文件名和摘要可能变化，应单独保留新旧记录。
