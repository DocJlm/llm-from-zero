# 1615 与 Lab111　换了预算，橙圈还在跟同一个点吗？

2026-12-10。第 1615 节[终点对照练习](../../docs/zh-cn/course/16-multimodal/flow-matching.md#flow-point-errors)沿用八峰分布、线性路径、全程、测试集。取 4,096 个起点，先问「哪个点离细网格参照最远」，再问「同一个起点多算几步会怎样」。只看橙圈的位置，很容易把这两件事混在一起。

| 方法 | 每点调用 | 步数 | 63 号距离 | 全集最大距离 | 最大偏差点 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 中点法 | 16 | 8 | 0.854900 | 0.854900 | 63 |
| 中点法 | 64 | 32 | 0.026828 | 0.040145 | 2427 |
| RK4（3/8） | 16 | 4 | 0.768298 | 0.768298 | 63 |
| RK4（3/8） | 64 | 16 | 0.003530 | 0.008876 | 2427 |

[旧页面实测](./flow-tracking-before.json)（`85061e334`）中，中点法从 16 次换到 64 次，标记从 63 移到 2427。现在选「固定编号」，切换方法和预算都保留所选编号。换路径或集合会回到「最大偏差」。表内用的是未舍入坐标之间的欧氏距离，屏幕上两对保留三位小数的坐标只适合估算。严格大于零且小于 `1e-6` 的距离用科学计数法显示。右图是 RK4 走 256 步的数值参照，不能把距离解读为相对解析真值的误差，也不能用一个点断定整组分布优劣。

## 哪些数字来自原始数组

[核验程序](./flow-tracking-data.py)调用[原读者包检查器](./part16-lab111-points-reader.py)的 `offline`，解压原包核 454 个成员，重算平均距离、最大偏差点与 64 方向的切片平方指标。临时副本另测不合法的调用预算、越界编号和数组末字节改动。六条路径各有 10 个合法的方法与预算组合，测试集 4,096 个位置，开发集 1,024 个位置。总计 6 × 10 × (4,096 + 1,024) = 307,200 次终点配对，同一起点会在不同组合中重复出现。

[复算结果](./flow-tracking-data.json)还核过 12 份预览 JSON。120 组里有 94 组的最大偏差点编号至少为 256。每幅图按原顺序只画前 256 个散点，另外保留全组最大偏差点的两对坐标。因此能圈出 2427，却不能在网页上随意选择第 2427 号。查任意合法编号用[下载包](../../docs/public/labs/flow-points/flow-points.zip)里的 [b_read_points.py](../../labs/111-flow-matching/b_read_points.py)。正文五条命令的前四条共享 63 号的样本 ID 和参照终点，最后一条用 2427 号复核 RK4 的最大距离。没有重算速度场、重新积分或训练模型。

## 图表与错误恢复

[组件](../../docs/.vitepress/theme/components/FlowPoints.vue)在缓存前检查[数据结构与数值关系](../../docs/.vitepress/theme/utils/flow-points.mjs)。[单元测试](../../tests/flow-points.test.mjs)遍历 120 × 256 个可选位置。网页端只能校验预览内的关系，全量统计仍需上面的离线复算。

旧版在重复一行 Euler 数据、缺少中点法 16 次这一行后，切走再切回仍显示「正在读取坐标…」。[故障脚本](./flow-tracking-faults.js)按 [Playwright 的请求模拟方法](https://playwright.dev/docs/mock)只替换当前浏览器的响应，保留磁盘上的每份原件。请求处理分别核对 [Fetch 的 HTTP 响应状态](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch)和 [Vue 侦听器的清理时机](https://vuejs.org/guide/essentials/watchers.html#side-effect-cleanup)。

[六种响应的实测](./flow-tracking-faults.json)覆盖重复组合、橙圈坐标不符、集合错误、坐标含 null、JSON 截断和 HTTP 404。每次都先出现错误提示，未保留旧图，恢复有效响应并点「重试」后均显示 63 号。另截住一次 G 线性全程的请求，切回八峰后观察到 `net::ERR_ABORTED`。再次选择 G 时能读到正确图表。

[浏览器脚本](./flow-tracking-after.js)在 320、360、1280 像素各核 120 组，分别查看最大偏差与固定 63 号，额外记录七次操作，合计 741 个观察时点。[核对程序](./flow-tracking.py)逐一检查点云 SVG 路径指纹、圆心、坐标、标签、读数、按钮状态和控件高度。另用方向键换模式、Home 和 End 选 0 与 255、换集合、复位、展开自测、跳转和返回。[三次实际下载](./flow-tracking-after.json)的 ZIP 摘要一致，每次都将五条命令在临时目录复跑。下表链接的六张组件截图均已逐张查看。两列取自不同方法，适合看两种标记的显示位置。数值对照用页首表格。

| 模拟视口 | 中点法固定 63 号 | RK4 标出最大偏差 |
| --- | --- | --- |
| 320 像素深色 | [固定](../../output/playwright/flow-tracking/fixed-320.png) | [最大](../../output/playwright/flow-tracking/maximum-320.png) |
| 360 像素浅色 | [固定](../../output/playwright/flow-tracking/fixed-360.png) | [最大](../../output/playwright/flow-tracking/maximum-360.png) |
| 1280 像素浅色 | [固定](../../output/playwright/flow-tracking/fixed-1280.png) | [最大](../../output/playwright/flow-tracking/maximum-1280.png) |

## 窄屏与全站检查

[调整前](./flow-tracking-old-widths.json)用 `4cd741afd` 观察到 320 像素宽、正文字号 22 像素时文档宽度达 441 像素。把四串不可拆分的行内公式拆成 17 段，让窄屏可在相邻项之间换行。窄屏下「每点调用」另占一行。[同一脚本](./flow-tracking-widths.js)复查三个宽度各七档字号（16 至 22 像素），检查整页是否超宽、表格外行内公式是否越过右边预留的 23 像素、标签内部是否断行。三项中至少一项失败的组合由 13/21 降至 [0/21](./flow-tracking-new-widths.json)。这里只调正文字号，未声称交互组件内所有字样都随之缩放。

[普通构建](./flow-tracking-build.json)使用 `88e539a29`，[606 项测试](./flow-tracking-test.json)通过，仍有压缩后超过 500 kB 的分块提示。[汇总核对](./flow-tracking-render.json)覆盖 509 个目录页、12,067 处正文区中文内链和 2,018 条来源记录。全站公式标记从 20,017 增到 20,030，增加的 13 处均来自本节的断行修改，块级公式仍为 4,167 处。[搜索对照](./flow-tracking-index.json)核 9,136 个目标和 173 个索引分组，434 条查询在全量与按需加载下结果一致。「固定编号再换预算」「最大偏差点编号」「复算脚本」分别在第 1、1、3 位命中本节。

[下载检查](../reader-archive-audit-v1/production-downloads.json)从 245 页取回 148 个本地 ZIP，核对源码目录、构建目录和 HTTP 响应的字节，检查顶层压缩包完整性和 689 个包内相对文件引用。未遍历嵌套压缩包、外链和文档内部锚点。此次没有重新核验全部来源的时效与许可，也没有测真机或公网。分包发布预演 `3819ec292` 早于这批改动，正式发布前需另行更新。

## 译本与代码片段的核对范围

easy-vibe 上游固定在 `130e9b75b28b524e8cc74e615fd9733a4e2b330d`。两课各核九种译本。每个版本的条目记录所读范围、对应原文、教学观察与技术疑点，重复的非空行依照核验程序的配对规则复用。新增的 18 条均登记为重复版本映射。

| 译本 | 单独阅读的非空行 | 映射的非空行 | JavaScript 代码块出现次数 | 单独解析未通过 |
| --- | ---: | ---: | ---: | ---: |
| [JavaScript 导论](../reading/easy-vibe-js-deep-20261210.jsonl) · [核验](../reading/easy-vibe-js-deep-20261210.json) | 3,742 | 1,829 | 297 | 54 |
| [JavaScript 运行环境](../reading/easy-vibe-js-runtime-20261210.jsonl) · [核验](../reading/easy-vibe-js-runtime-20261210.json) | 2,236 | 1,768 | 171 | 9 |

Node v22.23.2 以 `--input-type=module --check` 从标准输入逐段解析。54 处有重复声明，包括把两种写法放在同段的情况，9 处带 JSX。该统计受代码块边界与解析器限制，不能当成教程错误率。未执行上游代码、跑联网或性能练习，也未据组件标签登记上游组件源码已读。[固定文本清单](../reading-audit-20261108/text-queue.json)在本批记录时共 4,206 条，其中 1,287 条有相应范围的通读笔记、952 条为非教程、1,035 条为重复版本、932 条尚缺精确记录。

## 本地重查

以下命令在仓库根目录运行。需有完整实验归档与站点依赖。维护端沿用装有 NumPy 的环境以导入旧检查器。正文五条复算命令单独以 `-B -S -X utf8` 执行，只用标准库。构建记录会写入当前 HEAD，建议在验证副本中运行。保留两个旧版本的对照文件，下面只重做修订版。

~~~powershell
$qa = 'research/first-edition-review'
.venv-dense/Scripts/python.exe -B -X utf8 "$qa/flow-tracking-data.py"
python -B -X utf8 "$qa/search-status-build.py" test flow-tracking
python -B -X utf8 "$qa/search-status-build.py" build flow-tracking
node research/proof-pages-v1/check-search-index.mjs
python -B -X utf8 research/proof-pages-v1/check-production-math.py
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
~~~

保持预览，在另一终端把 `$cli` 设为本地 Playwright CLI 的 JavaScript 入口路径。下列命令全部结束后关闭预览。

~~~powershell
$qa = 'research/first-edition-review'
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node --max-old-space-size=6144 "$qa/split-ties-index.mjs" flow-tracking
.venv-dense/Scripts/python.exe -B -X utf8 "$qa/flow-tracking.py" $cli after
.venv-dense/Scripts/python.exe -B -X utf8 "$qa/flow-tracking.py" $cli faults
.venv-dense/Scripts/python.exe -B -X utf8 "$qa/flow-tracking.py" $cli new-widths
python -B -X utf8 "$qa/flow-tracking-render.py"
~~~
