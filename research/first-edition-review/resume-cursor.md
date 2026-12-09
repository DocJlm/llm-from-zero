# 第 1215 节　权重和动量都对，为什么还要核样本编号？

2026-12-10。[恢复练习](../../docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md#resume-cursor)把两个可能出错的选择放在一起。一个是读回动量还是把它清零，另一个是从已经用于更新的位置继续，还是从预取队列末尾继续。第 2 步的两项错误能恰好抵消，到第 3 步才看见权重分开。

## 怎么独立核对

固定目标序列为 `2, 6, 1, 3, 3, 5, -1, 1`，编号从 0 开始，每步用两条，只有一个预测值。第一步读 0、1 号。权重由 0 变成 2，动量由 0 变成 −4，下一条应读 2 号。用 4 当游标会跳过已经预取的 2、3 号。

[交互组件](../../docs/.vitepress/theme/components/ResumeCursor.vue)使用[直接求梯度的更新式](../../docs/.vitepress/theme/utils/resume-cursor.mjs)。正文中的 Python 脚本另起进程读回 JSON。为避免两处实现沿用同一种错误，[维护端检查器](./resume-cursor-data.py)从两条目标对应的损失之和出发，用有理数做差分。设目标为 $a,b$，平均损失为 $L(w)=((w-a)^2+(w-b)^2)/4$。展开两边的平方项可得

$$
L(w+1/2)-L(w-1/2)=w-(a+b)/2.
$$

两次取值相隔 1。对这里的二次函数，差分恰好等于中点导数。这一等式不能直接套给任意神经网络。

| 恢复方式 | 第 2 步编号 | 第 2 步梯度、动量、权重 | 第 3 步编号 | 第 3 步梯度、动量、权重 |
| --- | --- | --- | --- | --- |
| 完整 | 2、3 | 0，−2，3 | 4、5 | −1，−2，4 |
| 清空动量 | 2、3 | 0，0，2 | 4、5 | −2，−2，3 |
| 跳过一批 | 4、5 | −2，−4，4 | 6、7 | 4，2，3 |
| 两处都改 | 4、5 | −2，−2，3 | 6、7 | 3，2，2 |

第一行和第四行得到同一个 −2，一次来自旧动量的一半，另一次来自当前梯度。第二行和第三行到第 3 步又有相同的权重 3，动量却相反。[单元测试](../../tests/resume-cursor.test.mjs)最初手填第三行时错用了 4、5 号的均值。按实际编号 6、7 重算，均值应为 0，梯度为 4，权重为 3。修正预期后，四条路径均通过逐步检查。

[实跑记录](./resume-cursor-data.json)保留了连续运行、从文件重启的四条路径及各项中间值。脚本在临时目录执行，重复保存会触发 `FileExistsError`，原文件摘要保持不变。该例只保存固定程序需要的四个数，预取位置由题目指定。没有启动真实的异步加载器，没有调用 Adam 或分布式保存接口。第四编的[六步训练与调度器遗漏](../../docs/zh-cn/course/04-neural-networks/checkpoints-and-resume.md#漏一项状态-具体从哪一步分开)是另一份已有实验。

## 读者包能回答的问题

使用[原训练系统包](../../docs/public/labs/training-systems/training-systems.zip)和[成员清单](./part12-bundle.json)，核过 ZIP 的 SHA-256、完整性和 175 个成员。除组包生成的 START.txt 外，逐个对照仓库同名文件。没有替换原始实验结果、更新包或重跑分布式训练。

- [Lab72](../../labs/72-data-parallel-training/README.md) 两次运行的全批参照各完成两次优化器调用。原失败包的两个工作进程各尝试一次初始化，各完成零次更新。Linux 包两个进程各完成两次模型构造和两次优化器调用，分别处理 10 和 1 个有效目标。A、B 是两份独立对照，没有从 A 接着训练到 B。各进程的调用次数不能直接加成训练步数。
- [Lab73](../../labs/73-sharded-training-state/README.md) 从给定的逻辑步号 2 走到 3。核过[清单](../../labs/73-sharded-training-state/results/reference-v1/manifest.json)所列三个文件的字节数与摘要，以及[分片文件](../../labs/73-sharded-training-state/results/reference-v1/checkpoint.json)的坐标归属、共享别名、每组数值长度和有限性。两侧各保留 8 和 5 个有效坐标，每个坐标含参数、一阶矩和二阶矩，合计 39 个数。此轮没有重建共享对象或重算 Adam。
- [正文读取示例](../../docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md#resume-records)只清点字段。维护端另查分片索引和文件摘要。第 8 节已有的分布式异步保存示意代码不在本次执行范围。

## 浏览器与站点

[操作脚本](./resume-cursor.js)在 320 像素深色、360 和 1,280 像素浅色各完成六次状态检查。依次查看完整、只清空动量、两处都改、只跳过一批、恢复默认，以及跨章返回后的初始状态。用空格键和鼠标切换，回车展开解答，核对编号、目标、权重、正文表格和代码。第一次测试错误地把最后一个 CSS 类名当作样本状态，检查了实际 HTML 后改为按标记内容比较。[复测记录](./resume-cursor.json)还包含 16 至 22 像素七档正文字号的检查，交互控件单独核高度与溢出。每个视口都从页面实际下载，解压后由[复跑程序](./resume-cursor.py)用两段正文示例再次核算。

| 模拟视口 | 完整恢复 | 两处遗漏 |
| --- | --- | --- |
| 320 像素 | [正常](../../output/playwright/resume-cursor/saved-320.png) | [对照](../../output/playwright/resume-cursor/both-320.png) |
| 360 像素 | [正常](../../output/playwright/resume-cursor/saved-360.png) | [对照](../../output/playwright/resume-cursor/both-360.png) |
| 1280 像素 | [正常](../../output/playwright/resume-cursor/saved-1280.png) | [对照](../../output/playwright/resume-cursor/both-1280.png) |

六张截图逐张查看过。站点源码 `e2da1d287` 的 [613 项测试](./resume-cursor-test.json)通过，[普通构建](./resume-cursor-build.json)仍有压缩后超过 500 kB 的分块提示。[整站检查](./resume-cursor-render.json)覆盖 509 个目录页、12,075 处正文区中文内链、2,018 条来源记录、20,030 处公式标记及 9,139 个搜索目标。[分组与完整索引](./resume-cursor-index.json)对照 439 个查询，新增的三个小节各自命中第 1 位。[下载复核](../reader-archive-audit-v1/production-downloads.json)覆盖 245 页引用的 148 个本地 ZIP，未发现损坏的顶层包或缺失的包内相对文件。上述范围未涵盖真机、公网、外部来源时效与许可复核。正式发布前需更新此前的分包预演。

## 状态管理译本

easy-vibe 固定版本 `130e9b75b28b524e8cc74e615fd9733a4e2b330d` 的九份[状态管理译本笔记](../reading/easy-vibe-state-20261210.jsonl)映射到[简中记录](../reading/easy-vibe-root-33.jsonl)第 2 行。对照时繁中参照简中，其他非英语译本参照英语。去掉空行与首尾空白后按顺序映射相同内容，保留原文件行号。韩译第 497 行合并了标题和提示开头。合计 8,009 个非空行，单独读 3,785 行，映射 4,224 行。

[核验程序](../reading/easy-vibe-state-20261210.py)按清单对照版本、Git blob、字节和摘要。[结果](../reading/easy-vibe-state-20261210.json)覆盖 279 个围栏。Node v22.23.2 单独解析 144 个 JavaScript 围栏和 117 个 Vue 脚本，按代码摘要共 234 种文本。36 个位置独立解析时不通过，涉及同段多个默认导出和需要外围语法的对象选项。未编译 JSX 或模板，未执行上游代码、读取演示组件源码或实测库体积。[固定文本清单](../reading-audit-20261108/text-queue.json)仍有 914 条缺精确记录，译本没有重复计入原作。

## 复查命令

在带有完整实验记录和站点依赖的仓库副本根目录执行。命令会重新生成本批对应记录。

~~~powershell
$qa = 'research/first-edition-review'
python -B -X utf8 "$qa/resume-cursor-data.py"
python -B -X utf8 "$qa/search-status-build.py" test resume-cursor
python -B -X utf8 "$qa/search-status-build.py" build resume-cursor
node research/proof-pages-v1/check-search-index.mjs
python -B -X utf8 research/proof-pages-v1/check-production-math.py
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
~~~

保持预览，在另一终端把 `$cli` 设为本地 Playwright CLI 的 JavaScript 入口。全部结束后关闭预览。

~~~powershell
$qa = 'research/first-edition-review'
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node --max-old-space-size=6144 "$qa/split-ties-index.mjs" resume-cursor
python -B -X utf8 "$qa/resume-cursor.py" $cli
python -B -X utf8 "$qa/resume-cursor-render.py"
~~~
