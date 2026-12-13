# 第 1004 课的梯度和更新对照

2026-12-14。以网站提交 `c142e08487c8959601931a873ce5e733c1142c84` 为准。[第 1004 课](../../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md#optimizer-objects)增加一个练习，读者可以在两层的 Q、K、V、O 投影间切换，逐项查看一对低秩矩阵是否交给了当前优化器、梯度绝对值最大是多少、执行一步后数值改变了多少。

## 数据怎么得到

[复算脚本](optimizer-objects.py)调用本项目的[小模型对照函数](../reading/self-internlm-20261214-optimizer.py)，按[实测版本](../reading/self-internlm-20261214.md)使用 Python 3.12.10、PyTorch 2.4.1+cpu、Transformers 4.47.1、PEFT 0.11.1 和 Accelerate 0.34.2。种子 23 初始化随机两层模型。先做一步 SGD，再做三组独立对照。比较步骤前将种子重置为 31，使两组换矩阵实验的 Dropout 条件相同。这里单独重跑了三组，重建优化器的对照从相同起点出发。

|第一步后|当前 16 个矩阵中已登记|非零梯度|实际变化|
|---|---:|---:|---:|
|保留原矩阵|16|16|16|
|再次安装同名适配器，沿用旧优化器|0|8|0|
|再次安装同名适配器，重建优化器|16|8|8|

后两组的初始可训练张量字节和反向后的梯度字节分别具有相同摘要。三组都逐元素核对是否等于预期的一步更新。第 1 层 Q 的 B 矩阵在后两组的梯度最大值相同，改动从零变成约 0.0000453。生成与独立重跑的[数值记录](../../docs/.vitepress/theme/data/optimizer-objects.json)摘要相同。只在 CPU 上运行随机模型，未读入大模型权重。不能据此推断另一个训练任务也发生过相同的对象替换。

[显示函数](../../docs/.vitepress/theme/utils/optimizer-objects.mjs)把绝对值按三位有效数字显示，单独处理精确的零。[页面](../../docs/.vitepress/theme/components/OptimizerObjects.vue)只切换冻结记录。[五项测试](../../tests/optimizer-objects.test.mjs)核来源哈希、坐标、计数、数值精度和课程目录中的实际组件引用。首次局部构建发现相对导入层级少了一层，修复后重新生成目录并运行测试。目录仍为 549 篇正文、7 个导航页，682 项测试通过，未跳过。

## 两种规则各查一次

1. 按普通版和发布分包规则本地渲染 1002、1004、1507、1509、1510、ChatGLM 和混元 A13B 七页，另查 55 个关联 Markdown 目标存在。两版均提示分块超过 500 kB，cynefin 和 mermaid.core 两份脚本分别有 687,917、683,201 字节。没有上传。
2. [浏览器脚本](optimizer-ui.js)从 1509 搜索到新小节，另由 [Python](optimizer-ui.py)按 CPU 原始记录计算期望。三种选择 × 两层 × 四个投影，每个视窗与字号组合都核 24 组的按钮状态、全局计数、矩阵尺寸、登记、梯度和改动。宽 320 像素深色与 1280 像素浅色均试 17、22 像素字号，两版共 192 组。核对键盘、点击、展开练习、收藏和重开恢复。标题回到距顶部 85 像素。入口 27 个公式、1004 有 117 个，未见公式错误、横向溢出和页面错误。看过普通版四张截图，两版相应截图哈希相同。见[普通版](optimizer-ui-normal.json)与[分包规则版](optimizer-ui-pages.json)。
3. 全书两次生成 9,536 个搜索标题、187 个分片。每片都核摘要。[750 项查询](optimizer-search-cases.json)打开 186 个分片，84 项指定首位目标均命中。命中集合和前 16 个结果顺序的摘要分别相等。见[普通版](optimizer-scan-normal.json)和[分包规则版](optimizer-scan-pages.json)。
4. [累计检查](optimizer-expected.mjs)先核上次完整预览 graph-paths，归一实验下载路径，再比较前六页正文和全部公式。1004 新增了相对链接，按实际网址解析后与目录目标核对。下一次完整站点采用[累计预期](optimizer-expected.json)，即 556 页、557 个网址、20,761 个公式节点、4,197 个块级节点。这里只重建了七页，仍需后续整站检查。

## 重跑

在仓库根目录使用上述 CPU 环境运行 `python -B -X utf8 research/first-edition-review/optimizer-objects.py --check`。显式传 --write 可重建数值记录。站点沿用[上一批环境](adapters-review.md)，WORK 指新目录，OLD 指 graph-paths 完整站点。REV 是本页首段的版本。MODE 依次取 normal、pages，PORT 使用空闲的本地回环端口，此处分别为 4363、4364，CLI 指 Playwright CLI 的 JS 入口。

1. `npm.cmd run catalog` 后运行 `npm.cmd test`，把输出以 UTF-8 保存至 WORK/test.log。
2. `node --max-old-space-size=1100 research/first-edition-review/attention-preview.mjs MODE WORK REV --optimizer`
3. `python -B -X utf8 research/first-edition-review/optimizer-ui.py WORK MODE PORT CLI`
4. `node --max-old-space-size=1750 research/first-edition-review/attention-scan.mjs MODE REV optimizer`
5. 两版都跑完后，运行 `node --max-old-space-size=800 research/first-edition-review/optimizer-expected.mjs OLD WORK`。
