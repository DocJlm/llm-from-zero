# 两步答题练习与第十一编重放

2026-12-13。页面、脚本和读者包输入 `1591b68fdf47b9830aaa7c59c10ca9a74b6cb680`。[原作业与九组对照](../reading/leedl-hw12-20261213.md)解释第 177 步结束后再走 124 步会发生什么。下载包没有附带上游权重、讲义、环境代码或图片。网页只列本书用示例策略得到的有限对照。

## 号码和分数要分别核对

[第 1102 节](../../docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md)连到[第 1103 节](../../docs/zh-cn/course/11-reinforcement/baselines-values-advantages.md#stop-once)的练习，再到[第 1112 节](../../docs/zh-cn/course/11-reinforcement/evaluating-reasoning-training.md#episode-replay)的环境对照。两步奖励来自 Lab59 的 boundary 输入，号码串和重复给分的教学反例附在[练习程序](../../labs/59-advantage-estimators/episode_stop.py)。共用一串号码，上限 3、超限才停，采集得 7 分，下一题 5 号。重放得 3 分，下一题 6 号。独立抽题后都是 6 号，得分仍有差异。设上限为 1、超限才停，采集与重放都得 3 分，动作列表恰好以结束符收尾，却已超预算。正确的 1 步截断只有 1 分。

- [打包与解压检查](episode-stop-pack.py)对照代码归档 `e31ed18bf` 的 165 项，保留其中 163 项的全部字节。START.txt 和 Lab59 说明补入口，另加两份 Python 脚本。更新后 167 项，8,847,374 字节，SHA-256 为 `7473fc7b646eb3de3887cc87a889a1c551ec0831a0bbeb0b2b3650952c3e0756`。
- [Python 3.12.14](episode-stop-python3.12.14.json)及 [3.13.7](episode-stop-python3.13.7.json)各用 22 次程序调用核全部设置、两个快捷命令和六项单元测试。浏览器与程序共用 18 种设置的数据，另从步数与号码的闭式规则[独立核对](../../labs/59-advantage-estimators/test_episode_stop.py)。

## 重跑 58–65

[程序](episode-stop-regression.py)从原先[存档的命令列表](part11-archives.json)读取 26 条命令，在本轮压缩包的新解压目录执行。[结果](episode-stop-regression.json)包含每次命令、退出状态与输出摘要。复查先对 ZIP、逐成员及原命令表的摘要。新运行与存档各做自己的验证，再对照两次结果。Lab58、60、64 的 report.json 逐字节一致。59、61、62、63 的差异字段逐个列明，涉及时间、命令、执行环境和来源等记录。其余顶层字段逐项相同。

- 最初在 Python 3.12.14 上，Lab59 通过，Lab58 新建记录通过，原记录的严格软件检查拒绝跨补丁版本比较。保留原检查。改用 [Python 3.12.10 官方 64 位嵌入包](https://www.python.org/downloads/release/python-31210/)单独执行。下载包 SHA-256 为 `4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3`，主解释器代码签名有效。未注册为系统 Python。单独解压，不启用压缩包里的 python312._pth，进程内 PYTHONHOME 指向解压位置，PYTHONPATH 指向既有 NumPy 2.5.3 和 PyTorch 2.8.0+cpu 的包目录。脚本仅使用 CPU。
- Lab65 第一次汇总把整个选择记录判等，新旧目录的文件路径不同。复查改为同时要求每条路径与对应目录吻合，文件长度、摘要各自核对，再逐层检查内容。两组末次检查点分别对到两组参考文件，主训练和恢复训练各有 291 个张量叶子，每组文件的 SHA-256 也各自相同。两份主报告都只有 execution 里的耗时不同。验证选择、留出记录和调用计数相符，入选的是第 0 批，12 项检查通过。总计 129 次更新含恢复重走的部分，不代表一条独立的 129 步轨迹。

## 站点检查

[普通页](episode-stop-browser-normal.json)和[本地分包预览](episode-stop-browser-pages.json)用 Playwright CLI 运行[键盘脚本](episode-stop-browser.js)及[数值核对](episode-stop-browser.py)。普通页 4325，分包预览 4326。前者走站内下载，后者拦截预演 URL，以相同字节在本地替代尚未发布的附件。各三次下载都解压跑了全部 18 种设置。未发送真实发布请求。

- 每版分别在 320、390、1280 宽度下用键盘检查 54 个设置，另核初始和返回状态，每次测 16、19、22 像素正文。三次跨页跳转核标题、焦点和可见性。两条新查询各测三种宽度。两种宽度复核收藏、回到原段落再取消。九对截图摘要一致。实际查看普通版 320 默认、390 分开、1280 默认，以及分包版 320 分开和 390 搜索。
- [全书](episode-stop-checked.json) 637 项测试通过。两版 554 个目录页、13,103 处站内正文链接，10,203 处带片段。无未定位目标。两版 [9,516 个标题与 20,717 个公式节点](episode-stop-index.json)，去掉新增两标题后与上版层级一致，逐页 TeX 顺序未变。[730 组搜索](episode-stop-search.json)两版的命中集合和前十六位次序相同。39,498 个分数存在微小差异，最大绝对差约 5.46 × 10⁻¹²。
- [普通站内 197 包](episode-stop-downloads.json)核 825 处相对文件引用，[分包站内 168 包](episode-stop-pages-downloads.json)核 561 处。29 件预演附件的地址、页面来源和字节对回普通版。20 个历史包另列。额外逐件从本地 HTTP 读回[普通版 3,520 件](episode-stop-assets-normal.json)与[分包版 3,483 件](episode-stop-assets-pages.json)按需映射的静态文件。后者对 49 个排除地址另发 HEAD 确认 404。

复现步骤沿用[上批的两版预览说明](speaker-split.md)。预览根为本地项目缓存下的 `episode-stop-20261213`。改用本页输入，端口分别为 4325 和 4326，文件前缀用 episode-stop。索引命令改为 `node research/first-edition-review/local-preview-index.mjs $work episode-stop speaker-split`。先生成 `episode-stop-index.json`，其余使用相应命名的浏览器、资源、搜索与交叉核对脚本。这些都在本地执行，构建仍有大分块提示，目录缺少映射资源的独立实体，不能部署，不能替代最终归档、上传及线上验收。
