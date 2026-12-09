# 第三编实验包、分类代码与 70 种划分

2026-12-10。第 312、313 节原来要求在仓库中找到 Lab10。现在从[实验手册](../../docs/zh-cn/labs/index.md)、[独立实验](../../docs/zh-cn/labs/document-splits.md)和第三编八篇正文都能取得[第三编实验包](../../docs/public/labs/math-ml/math-ml-v1.zip)。压缩包包含本书原创练习，没有捆绑解释器、外部依赖或上游教程。

## 从下载包跑起

[打包和回放](./math-reader-bundle.py)逐个选定文件，保持 Python 和依赖文件原始字节，说明中的 14 个章节相对链接改指向配套站点。带中文和空格的独立临时目录中解压，读者不需要访问作者仓库即可计算。包内有项目许可、来源说明和逐文件摘要。可用固定版本的 Python 与 NumPy 从仓库根目录运行该脚本，已有同名 ZIP 若字节不同会停止。依赖安装单独执行。

[实跑记录](./math-reader-bundle.json)使用 Windows、CPython 3.13.7、NumPy 2.5.2。示例、测试和分法打印共 20 条成功命令，另取整表 JSON，并检查三个非法分法编号。Lab05、07、08、09、10、11 分别通过 12、16、17、19、25、19 项检查，合计 108 项。Lab06 属于第二编，本包没有改写或挪用其 Notebook。Lab08、09、11 有小规模训练，Lab10 的标签与分数是构造输入。未做真实模型能力推断或云端训练。

## 先区分两个分母

[六份全栈开发译文笔记](../reading/easy-vibe-fullstack-b-20261210.jsonl)第 6.1 节的指标名称容易引起歧义。回到[第 107 节](../../docs/zh-cn/course/01-understanding-models/evidence-and-evaluation.md)和[第 313 节](../../docs/zh-cn/course/03-math-ml/classification-metrics-and-thresholds.md)，[独立按集合计数](../reading/easy-vibe-fullstack-b-20261210.json)再与 Lab10 比较。全猜普通反馈能拿 90% 准确率，求助召回率为 0，精确率未定义。第 313 节十行手算得到 7/10、3/4、3/5，分别对应总体准确率、预测成代码中的命中率、真实代码中的找回率。

[改动前后复跑](./math-reader-listings.json)由[脚本](./math-reader-listings.py)直接提取四段独立 Python 代码。旧版在 44 种故意错误输入中有 26 种正常返回，另一些在更晚步骤才报错。只按值比较会把布尔值混入整数标签，把浮点标签拿去作列表下标。候选阈值仅有 NaN 时旧例仍选出 NaN。越界概率 1.1 落在两箱之外，原来十条只统计到九条。补查类型、类别表唯一性、范围、长度和分箱边界后，44 种均明确报 ValueError，正常示例的打印结果保持不变。示例使用内置列表、整数和浮点数，完整实验还接受满足其数值类型约定的其他对象。

## 文档编号能帮多少忙

[组合程序](../../labs/10-evaluation/split_grid.py)调用已有查表器。独立测试按编号首字母重算每次回退与每项对错，遍历全部 70 个训练集合。共有文档数取 0、2、4，分法数取 6、48、16。24 次满分中 8 次含有两次回退，另 16 次每段都能查到。把所有判定相加有 184/280 命中，限定文档互斥则为 8/24。把平票改成 1 仍有 24 次满分。重复使用同一组段落，不能声称有 280 个独立观测。

[网页单元测试](../../tests/document-splits.test.mjs)按包内 Python 生成的整表逐项比较，另验非法编号和调用后修改。第 2、4、15、49 种分别展示猜中、猜错、全错与全部查到。同一组数据下，每份恰好两段，所以共有文档数才等于验证中可查到的段数。

## 读者操作和一次漏检

初版 5ade9c657 的[生产记录](./math-reader-review.json)包含 509 个目录页、2,006 条来源和实际 ZIP 下载检查。[原浏览器脚本](./math-reader-reader.js)按三个视口共核 228 个界面状态，检查全部 70 种、四个预设、键盘、字号、答题展开与实际下载。[原始结果](./math-reader-reader.json)功能通过，但[深色截图](../../output/playwright/math-reader/changed-320.png)的选中按钮难读。[取色](./math-reader-before.json)算得 1.845∶1。原来 `:global(.dark)` 后面的局部选择器在编译时丢失，最终只剩 `.dark`。将根选择器改为 `.dark .split-desk`，并将该组件加入[编译回归](../../tests/scoped-dark-labs.test.mjs)，先复现一项失败，修正后四项全部通过。

[复测脚本](./math-reader-palette.py)在各自独立的浏览器会话里从成品取七组不透明前景与背景，按 [W3C 的亮度公式](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)计算。首轮分包预演的[修正结果](./math-reader-pages.json)中，320 深色选中按钮为 12.49∶1，三个视口所测最小值依次是 5.99、5.62、5.62。已逐张检查初版 9 张图，复测 6 张浅色图摘要相同，另查看 3 张变动的深色图，含[最大字号](../../output/playwright/math-reader-pages/largest-320.png)。这是模拟视口与局部样式检查，未涵盖真机和全部无障碍条件。

最新版本的来源数量随第 209 节新增 Python 与 PowerShell 两处来源而增加。最终构建范围和分包依据另见 [Pages 预演](./pages-rehearsal.md)。
