# 把窗口缩窄后，能否回到昨天读的那一段？

2026-12-10，基线 `5f21f5457`，修订版 `a49ae0fd9`。这里的“返回”指在同一个浏览器中打开“我的阅读与收藏”，点最近阅读中的文章。全程使用本地普通构建和独立的 Chromium 测试会话。

## 先认段落，再量距离

在图像扩散课读到第 6.14 节末尾核对有理数的段落。初次阅读时浏览器宽 1,280 像素，段落高约 94 像素。从阅读列表回来时宽度改成 360，原段落变成约 189 像素高，前面几百段也换了行。只记下第一次向下滚过的 50,957 像素，回来时屏幕上出现了第 5.13 节的末尾。[修订前截图](../../output/playwright/reading-position/before-narrow.png)和[修订后截图](../../output/playwright/reading-position/after-narrow.png)都在点完同一个列表项后截取。后者能读到原段落，下一个标题是 6.15。

[同一份操作脚本](./reading-position.js)在主线课、实验、论文、家族和资源中各取一篇，分别是图像扩散、Lab150 卡片改字实验、Kimi Linear 论文、Kimi Linear 家族页和显存账本。每篇只抽一个普通正文段落。选取直接子段落里文字至少 36 个字符、高度大于 25 像素的候选，取候选数乘 0.58 向下取整所得下标。起始时让段落高度约四分之一的位置落在视口顶端以下 128 像素。记录起始比例，打开列表，调整宽度，再点回文章。

通过条件为原段落仍覆盖参考线，所在小节匹配，且按新段高折算的原位置离参考线至多 2 个 CSS 像素。脚本复核两次的段落序号、前 28 个字符和测试脚本哈希。测的是段内几何比例，折行会改变字的位置。

| 保存宽度 → 返回宽度 | [修订前](./reading-position-before.json) | [修订后](./reading-position-after.json) | 修订后最大偏差，约合 CSS 像素 |
| --- | ---: | ---: | ---: |
| 1280 → 360 | 0/5 | 5/5 | 0.323 |
| 320 → 1280 | 0/5 | 5/5 | 0.484 |
| 360 → 360 | 4/5 | 5/5 | 0 |

## 为什么宽度没变也会偏

只看扩散课，另做一次 [360 像素逐帧检查](./reading-position-load.js)。每逢正文高度、滚动距离、目标段首位置或示例数量发生变化时记录一行。两次开始时段首都在视口顶端以下 81.70 像素。

| 时刻 | [旧版段首坐标](./reading-position-load-before.json) | [新版段首坐标](./reading-position-load-after.json) |
| --- | ---: | ---: |
| 首次恢复，七个示例还没出现 | −5,820.80 | 81.20 |
| 七个示例刚出现 | −7,267.30 | 80.70 |
| 采样结束 | −7,267.30 | 81.70 |

负数表示段首在视口上方。旧版首次恢复时就错了，随后正文继续增长，滚动位置也变了。最终偏差为 7,349 像素，不能把它全算成后来插入的七个示例的高度。

[定位逻辑](../../docs/.vitepress/theme/utils/readingPosition.js)沿正文同级元素找最近的一级至三级标题，记录标题标识、元素类型、小节内同类序号、块内比例和剩余空隙。组件内部的小标题不会参与这一步。原有标题、章节名和滚动距离保留，新增的定位字段不存段落原文。找不到块时回到对应标题，标题也消失或旧版没有定位字段时使用原滚动距离。

[阅读组件](../../docs/.vitepress/theme/components/ReadingProgress.vue)在页面切换完成后先等一轮更新和 80 毫秒，再尝试定位。已有有效记录时，最多再观察三秒文章尺寸变化。手指、指针、键盘、滚轮、网址片段变化和离开文章会终止校正。直接指定小节时跳过自动恢复。实测指定的第二个二级标题位于视口内约 124 像素处。另一次手动滚动后把正文下内距改为 110 像素，滚动距离仍为 5,251 像素。

实现时查阅 [Vue 的更新时机说明](https://vuejs.org/guide/essentials/watchers)、[元素尺寸变化通知](https://developer.mozilla.org/en-US/docs/Web/API/ResizeObserver)、[按视口坐标取元素](https://developer.mozilla.org/en-US/docs/Web/API/Document/elementsFromPoint)及[元素边界](https://developer.mozilla.org/en-US/docs/Web/API/Element/getBoundingClientRect)。原组件沿用 Datawhale easy-vibe 的 CC BY-NC-SA 4.0 标注。本轮新增定位算法、兼容字段、恢复与取消逻辑，另更新[读者说明](../../docs/zh-cn/reading.md)。

## 还有哪些操作检查过

- [控件复测](./reading-position-controls.json)中，在阅读列表调字号与行距。360 像素宽时把 17 像素字调到 22，行高从 31.45 变为 48.4 像素，显存账本的原段落从约 189 增至 387 像素，参考点偏差约 0.31 像素。1280 像素宽时从 22 调到 16，行高从 48.4 变成 24，偏差约 0.08 像素。
- 用临时会话分别写入无定位字段的旧版书签和定位字段损坏的记录，恢复值分别为 1,546 和 2,032 像素，与写入的距离相同。320、768、1280 三种宽度复测拖动和回顶，前两种还检查目录。另在 360 像素触摸仿真中轻点回顶。
- [测试](./reading-position-test.json)共通过 586 项，含[五项新增测试](../../tests/reading-position.test.mjs)。[构建](./reading-position-build.json)成功，仍有大分块警告。[成品复核](./reading-position-render.json)覆盖 目录中的 502 篇内容及 7 个导航页、12,052 处正文中文站内链接、2,016 条来源记录、20,007 个公式标记及 148 份当前下载包。还对照索引文件和本地 HTTP 响应，在 512 个页面找到 9,130 个唯一的搜索目标，其中 13 个分布于三份实验附页。站点地图另含根路径，共 513 条。

## 复跑和边界

使用上面的修订版站点源码和本批复核脚本。运行 `npm.cmd test` 和 `npm.cmd run build`，保留对应版本的测试及构建记录。用 `node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort` 启动本地预览，确认中文首页响应成功。以下命令从仓库根目录执行，`$cli` 指向本地 Playwright CLI 的 `playwright-cli.js`。复跑会重写相应检查记录，应在单独的验证副本中做。

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
node research/proof-pages-v1/check-search-index.mjs
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
python -B -X utf8 research/first-edition-review/reading-position.py $cli after
python -B -X utf8 research/first-edition-review/reading-position-load.py $cli after
python -B -X utf8 research/first-edition-review/reading-position-controls.py $cli
python -B -X utf8 research/first-edition-review/reading-position-render.py
```

历史对照保留在 `before` 记录中。当前复核脚本将其绑定到历史截图和操作脚本。若要重做基线，须用旧版构建生成匹配的公式记录，在前两条浏览器命令中改用 `before`。

换设备不会同步。滚动停止后有 180 毫秒的延迟保存窗口，立即离开可能来不及落盘。同类段落增删或改序会影响序号，超过观察期限、正文总高度不变而内部重排、停留在原页直接旋转设备也未获保证。没有逐一实测每个段落、长表格、代码块、每种网络、其他浏览器或手机真机。来源记录数和渲染标记不能代替原文时效与数学内容的逐篇审校。此次未重做发布分包，未上传或公开。
