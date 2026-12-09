# 分数不动，预测有几处变了

[第 312 节](../../docs/zh-cn/course/03-math-ml/data-splits-and-generalization.md)新增一个追问。从课文进入 [Lab10](../../docs/zh-cn/labs/document-splits.md#tie-rule)，选定一种划分，再切换训练票数相同且查不到文档时的猜法。网页默认猜 0，原脚本和 ZIP 保持不变。新增的 `compare_ties.py` 是读者从实验页保存到解压目录的练习。

## 两个对照怎样读

第 2 种和第 21 种训练只交换 A2、D1。D2 两次都留在验证里。默认猜 0 时两次都满分，D2 先靠回退，后靠查表。两份验证集只重叠三段。

另一组对照固定每次划分，单独改变平票规则。按已有的八段教学数据，0 和 1 各有四段。训练恰好平票有 $6\times6=36$ 种，每个标签从四段里选两段。

| 训练恰好平票时 | 分法数 | 每种改变几条预测 | 每种答对数的变化 |
| --- | ---: | ---: | --- |
| 四份文档都在两侧 | 16 | 0 | 都是 4 |
| 两份文档在两侧 | 16 | 2 | 8 种少 2 段，8 种多 2 段 |
| 没有文档在两侧 | 4 | 4 | 都是 2 |

剩下 34 种训练票数有高低。合计有 20 种分法会改变至少一条预测，16 种会改变总分。两套规则都在 280 次判定里答对 184 次，有 48 次预测不同。两套规则各 24 次满分，共同满分 16 次。这些是重复使用八条记录的穷举值。

## 怎样核对

[复算脚本](./split-ties-reference.py)先验 ZIP 和成员摘要，再从正文抽取唯一一个 Python 代码块。在临时目录解包，把代码放到说明指定的位置，用 Python 的 `-B -S -X utf8` 运行。另按同文档的另一个段落编号是否出现在训练中、标签票数降序及指定平票优先级，独立枚举两套规则。不依赖网页的实现。默认的 70 条完整记录同时与包中 `split_grid.py --json` 的实跑输出和前次保存的记录核对。[实际输出与变化位置](./split-ties-reference.json)含 48 处段落编号和分法编号。

[控件](../../docs/.vitepress/theme/components/DocumentSplits.vue)保留原滑块和默认选择，增加第 18、21 种快捷入口、训练票数、两个单选项及当前规则解释。[预测函数](../../docs/.vitepress/theme/utils/document-splits.mjs)在训练票数相同时采用选定值，查表优先于回退。核对 [Vue 单选项的值绑定](https://vuejs.org/guide/essentials/forms.html#radio)和[计算属性](https://vuejs.org/guide/essentials/computed.html)。文档为当前指南，实际构建使用锁定的 Vue 3.5.29。键盘检查参考 [Playwright Locator](https://playwright.dev/docs/api/class-locator#locator-press)。本次未重测其他框架。

## 为什么检查通过了还要改按钮

[普通构建](./split-ties-build.json) `d66c1ac12` 和[样式修订版](./split-ties-fit-stage.json) `3819ec292` 分别通过 [600 项测试](./split-ties-test.json)和[同一批复测](./split-ties-fit-test.json)。普通版浏览器检查能发现内容横向溢出，仍然放过了一个问题。将正文调到 22 像素，六个按钮上的“种”在部分宽度下都掉到了第二行。文字换行本身就能避免溢出，单查宽度看不出这个现象。

对照 [360 像素修订前](../../output/playwright/split-ties/large-360.png)与[修订后](../../output/playwright/split-ties-fit/large-360.png)，按钮从每行三个变为两个。[1280 像素修订前](../../output/playwright/split-ties/large-1280.png)与[修订后](../../output/playwright/split-ties-fit/large-1280.png)为六个变三个。页面除去导航和边栏后，可用正文宽度只有 574 像素。改用按容器字号计算的列数，较大字号得到更多横向空间。原理参见 [W3C 对容器查询中相对长度的说明](https://www.w3.org/TR/css-conditional-5/#container-queries)。还检查了 [320 像素深色下的平票切换](../../output/playwright/split-ties-fit/change-320.png)与[同宽最大字号](../../output/playwright/split-ties-fit/large-320.png)。

[文字行数检查](./split-ties-lines.js)通过阅读设置实调 16 至 22 像素七档字号，每档覆盖 320 至 1920 像素间的 21 个宽度。用文字范围的非零宽度矩形数出不同的行顶坐标。每组只要一个快捷按钮超过一行就记一次。[原版](./split-ties-before.json)有 27/147 组断行，[修订版](./split-ties-after.json)为 0/147。两版都没有测到横向溢出。为留出横向空间，部分默认字号场景也会增加按钮行数。

两次的站点输入经 Git 对照，只改了一个组件的样式。第一次使用普通预览，第二次使用本地分包预览。分别[实测原版](./split-ties.json)和[实测修订版](./split-ties-fit-ui.json)，每次使用 320 深色、360 和 1280 浅色三个模拟视口。每视口 155 次检查，含两套规则各 70 种分法、重复切换、最大字号及刷新回默认值。核对单选键盘操作、快捷按钮、训练编号、两类票数、回退、四个判定与状态文字。另查折叠追问、渲染后的代码与源码一致、实际下载的第三编包可复算。两次共 12 张控件截图均已查看。截图时临时增高视口以容纳整个组件。没有测移动真机或屏幕朗读器。

## 两套成品还有哪些差别

- [普通版](./split-ties-render.json)静态检查 509 个目录页面、12,056 处正文区站内中文链接、2,016 条来源记录和 20,008 个公式标记。9,131 个搜索目标在 512 个页面上均有唯一锚点。覆盖脚本检查到的内容，不代表来源仍然有效或公式推导正确。
- [全文索引](./split-ties-index.json)含 175 组。原有 422 条查询另加“只换平票规则”“谁的满分会消失”和 `compare_ties`。在普通构建中，新增三项的目标均为第一条。[预演版](./split-ties-fit-pages.json)也有 175 组。两套各核全部分组的 HTTP 字节和重组摘要，分别比较全量与按需检索的完整结果。跨版本时有 4,512 个小节编号变化，按网址核对 3,788,761 条词频一致，425 条查询的命中集合和前 16 名顺序相同。旧版预演复跑使用当时的脚本和输入。本次[跨构建比较](./search-parts-pages.mjs)通过可选参数选择新记录，并对照普通版完整结果的合并摘要。
- [目录和下载对照](./split-ties-fit-files.json)在预演目录核到 6,007 个文件，共 739,837,747 字节。148 个当前 ZIP 中 119 个留在站内，29 个放在本地附件目录。逐文件校验 148 份，浏览器实际下载第三编包。两次构建均有大分块警告。[汇总记录](./split-ties-fit-summary.json)仅为本地检查，未创建发布标签、上传附件或部署站点。

## 复跑

所有命令均在仓库根目录、按锁文件安装依赖的独立核查副本中运行。脚本覆盖本批同名 JSON 和截图，先保存旧结果。用本地 Playwright CLI 入口 `playwright-cli.js` 的实际路径给 `$cli` 赋值。历史记录标明各自的站点输入提交，复核脚本和笔记有些晚于构建。重新生成时按真实提交写回，保留同一对基线和样式修改，不手动改已有摘要。

第一步，用普通版站点输入 `d66c1ac12` 做下列检查。预览在独立终端启动，后续命令等服务就绪再执行。

```powershell
python -B -X utf8 research/first-edition-review/split-ties-reference.py
python -B -X utf8 research/first-edition-review/search-status-build.py test split-ties
python -B -X utf8 research/first-edition-review/search-status-build.py build split-ties
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
python -B -X utf8 research/first-edition-review/split-ties.py $cli
python -B -X utf8 research/first-edition-review/split-ties-lines.py $cli before
python -B -X utf8 research/first-edition-review/split-ties-render.py
```

第二步，关闭 4267，保留普通站 `dist`。切换到样式修订版 `3819ec292` 对应的站点输入，继续使用本批核查脚本。把新分包命令打印的结果目录绝对路径存到 `$folder`。仅给 `pages` 子目录提供本地预览。等待 4268 就绪再做浏览器与 HTTP 检查，结束后关闭预览。

```powershell
python -B -X utf8 research/first-edition-review/split-ties-fit-build.py test
python -B -X utf8 research/first-edition-review/split-ties-fit-build.py stage
python -B -X utf8 research/first-edition-review/split-ties-fit.py $folder files
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4268 --strictPort --outDir "$folder/pages"
python -B -X utf8 research/first-edition-review/split-ties-lines.py $cli after
node --max-old-space-size=6144 research/first-edition-review/search-parts-pages.mjs $folder split-ties-fit
python -B -X utf8 research/first-edition-review/split-ties-fit.py $folder summary
```
