# 样本顺序能改变什么

2026-12-30。从第 202 课的[环境条件](../../docs/zh-cn/course/02-computer-python/python-install-environments.md#three-environment-records)到第 506 课的[最后一批](../../docs/zh-cn/course/05-text-language/perplexity.md#last-batch-rank)，再到第 902 课的[第一个记录点](../../docs/zh-cn/course/09-modern-architectures/scaling-laws.md#one-size-many-points)。原始问题来自固定作业。见[依赖清单与锁文件对照](../reading/diy-platform-20261230.md)和[输入、训练步数与验证计分](../reading/scaling-batch-20261230.md)。先核作业实际读取什么，再在教材中用给定的三类概率和自造输入演示分母的影响。

## 把计算和操作对在一起

[页面算法](../../docs/.vitepress/theme/utils/batch-perplexity.mjs)按每批大小还原损失总和。[交互练习](../../docs/.vitepress/theme/components/BatchPerplexity.vue)按 65 条样本画出分组，标出难样本、两种算法下的权重、PPL 及同一条比较线。容量 16 时，难样本从最前移到最后，甲按各批等权计算的 PPL 从 2.071 升至 3.482，乙恒为 3。甲按目标等权时始终约为 2.087。

[测试](../../tests/batch-perplexity.test.mjs)逐项算平均损失，并按批容量和样本位置组合比对 CPU 的 390 项实测摘要。首次核摘要时，JavaScript 的 7.999999999999998 四舍五入后写成 8，Python 的浮点数 JSON 写成 8.0。改成在统一保留十位小数的数值精度后再判断整数，最终摘要相同。没有调整概率表或放宽分数检查。

[局部构建](batch-perplexity-20261230.py)使用课文原 Markdown 配置、主题 CSS 和组件，临时目录只放三节课、图与入口。实际访问时，320 像素用触屏，1280 像素用键盘，每种宽度各用 17 像素浅色与 22 像素深色。[操作程序](batch-perplexity-20261230.js)先展开 202 课的条件说明，再到 902 课打开记录问题，沿链接进入 506 课。实按容量、首尾按钮和键盘，另通过页面输入事件逐个检验 65 个位置。最后展开容量 8 的追问，跳回 902 课。

每个配置 390 个状态，合计 1,560 个，整页和组件的最大横向溢出均为 0。各档三次名次变化对应的情形相同。抽看了窄屏两种字号、桌面两种字号的五张图。[回执](batch-perplexity-20261230.json)保留八张图的摘要。退出前临时目录共 109 个文件、4,075,300 字节，目录已撤去。再运行一次，三页渲染摘要和所有状态计数保持相同，临时目录也已撤去。以上不代替全站导航、发布包和线上检查。

## 谁能从搜索直接找到这一题

[重建程序](batch-perplexity-20261230-search.mjs)按目录顺序渲染 560 页 Markdown，对六个有改动的页面另核普通正文与搜索渲染的标题，再在内存中构建 MiniSearch 索引、分片并用网页加载器查询。使用目录顺序，输出分片数不要求和构建器并发处理页面时相同。以[上轮整站回执](reader-integrated-20261230.json)的同序索引为基准。以下三次均使用同一套搜索代码。

| 作者输入 | 可检索小节 | 搜“连接失效 按钮” | 搜“连接已失效 按钮” |
| --- | ---: | --- | --- |
| `99365d208` | 9,903 | 只复算旧查询 | 只复算旧查询 |
| `5b671ded4` | 9,904 | 空 | Lab114 第一节 |
| `24a7295db` | 9,904 | Lab114 第一节 | Lab114 第一节 |

初查新增查询时，第五项没有命中。[分词函数](../../docs/.vitepress/search-tokenizer.mjs)将连续汉字切成相邻两字。“连接失效”需要“接失”，而原句“连接已失效”在这个位置是“接已”和“已失”。完整词串没有命中。保留原句，并在[题解](../../docs/zh-cn/labs/multimodal-evidence-assistant.md)追问按钮消失能否推出上一次保存失败。原来的授课逻辑与安装文件没有变。[单页回执](evidence-buttons-20261230-render.json)已按修订后的题解更新。首次题解的渲染记录仍可在提交 `94dfe9264` 中找到。

三个输入的 560 个标题均把对应页面排第一。758 条既有查询保留相同的三条空结果和 92 个固定首项。从旧基准到本轮末次，10 条的命中数增加，首项没有变。另查 215 个目标，排名均未变，其中 210 个在第一位。另五个目标原来就未排第一，见[此前检索结果](reader-integrated-20261230.md)。新测的七条均在末次命中首项，包括课程新标题、“难样本 权重”、“40,960 个编号”、“82 行的旧清单”、上表的两种问法和 `browser-MIT.txt`。这些计数口径可能重叠。见[三次重建的摘要及逐条差异](batch-perplexity-20261230-search.json)。最初汇总把每项的五个字段铺平成 50 个值，改成逐条记录后以相同输入重跑，十条差异、标题、查询摘要和各次索引摘要全部相同。

## 目录校对时只读下载包

原先执行常规建目录命令时，29 个计划附件均按需省略，下载检查在写表前停止。新增[只读校对](../../scripts/check-sparse-downloads.mjs)，从索引标志区分按需省略和意外缺失。对于本地有文件的情形也核实文件内容与索引一致。按[使用说明](../../publishing/README.md)运行后，201 个现用 ZIP 均从 Git 流式读取，共 882,863,663 字节，包含 29 个另列的附件。校验总表、课程目录的内容和修改时间均未变。221 个 ZIP 仍按需省略，包括不列入现用总表的 20 个历史版本。没有生成可发布的站点或将 ZIP 恢复到工作区。

[临时小仓库测试](../../tests/check-sparse-downloads.test.mjs)涵盖相同文件名、只展开部分文件、误删、改动、额外 ZIP、过期附件和过期总表。结合目录、ZIP、分批、滑窗、消息、笔记与搜索渲染等 41 项 Node 测试通过。

### 如何复查

在作者库根目录使用本次依赖与 Git 历史。浏览器步骤使用 Playwright CLI 的 JS 入口。三次重建只在内存中展开搜索索引，需预留相应内存。

```powershell
npm run catalog -- --check-sparse
node --test tests/check-sparse-downloads.test.mjs tests/archive-inventory.test.mjs tests/zip-checksums.test.mjs tests/batch-perplexity.test.mjs tests/catalog-source-versions.test.mjs tests/window-scores.test.mjs tests/search-markdown.test.mjs tests/evidence-notebook.test.mjs tests/message-visibility.test.mjs
python -B -X utf8 research/first-edition-review/batch-perplexity-20261230.py $cli
node --expose-gc --max-old-space-size=3200 research/first-edition-review/batch-perplexity-20261230-search.mjs
```
