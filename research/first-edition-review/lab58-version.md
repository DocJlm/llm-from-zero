# 从自己的 Lab58 结果开始

2026-12-13。网页和下载输入 `14bc94076f3e185ad1257420d7c8d0f15d26dda0`。[第 1102 节](../../docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md#check-your-run)把检查分成两条路径。[Lab58 的说明](../../labs/58-policy-gradient-tree/README.md)与 [START.txt 生成入口](part11-bundle.py)也先教生成和复核自己的记录，再提示复核随包记录所需的软件版本。对照了 [PyTorch 的 2.8.0 安装说明](https://pytorch.org/get-started/previous-versions/)与 [Python 的版本读取接口](https://docs.python.org/3.12/library/platform.html#platform.python_version)。网页安装命令仅核对文本，本轮使用已有 CPU 依赖，没有按该命令重装 PyTorch。

## 软件检查实际拒绝了什么

[第十一编上一轮复跑](episode-stop.md)在 Python 3.12.14 上遇到 Lab58 原记录的软件版本检查。原 run_lab.py 保存解释器、PyTorch、设备、数据类型、线程数，verify_saved.py 在检查数值之前就要求这些字段相同，第一步检查点的恢复也会查这些值。原来“先检查原记录”的起步说明容易使读者把环境不符误以为梯度错误。保留两处严格检查。

| 从新解压的包各做一次 | [3.12.10](lab58-version-python3.12.10.json) | [3.12.14](lab58-version-python3.12.14.json) |
| --- | --- | --- |
| 当前环境生成新记录，再检查新记录 | 通过 | 通过 |
| 从自己的第一步检查点续算第二步 | 与自己的连续执行相同 | 与自己的连续执行相同 |
| 检查 cpu-formal-v1 的报告 | 通过 | 软件版本不符 |
| 从 cpu-formal-v1 第一步续算 | 与连续执行相同 | 版本不符，未写续算文件 |

两组使用 PyTorch 2.8.0+cpu，各自的新记录均通过 30 项检查，包含 18 个差分坐标，最大绝对差约 1.78 × 10⁻¹⁰。[驱动程序](lab58-version-pack.py)逐行核对包内两份说明和页面的四条命令，再执行两种续算。3.12.10 新旧报告逐字节相同。3.12.14 的报告与随包原件相比，只有 software 顶层字段不同，单独核该字段后只有 Python 补丁版本不同。3.12.14 返回的两个非零退出状态另查错误文本，防止把无关错误记成正确拒绝。

[单字段实验](lab58-version-faults.py)在临时副本中修改版本、输入表摘要、更新次数、梯度、差分计数、第一步参数、带位置的检查点与续算记录。12 次修改逐项核错因，修改前和每次还原后都检查无改动版本，[共 13 次通过](lab58-version-faults.json)。范围限于这些字段、普通解释器模式和已核对的包，不能推断任意损坏都能查出。

## 两次打包之间

新版第十一编 ZIP 有 167 项，8,848,137 字节。SHA-256 为 `0e0e6c1195612adb68a2fad02d448e83a228fa6c903ebbab21d2833d96ac9424`。对照提交 `80b065bad`，只改变 START.txt 和 Lab58 的 README.md。165 项字节保持一致。八项原实验、26 条命令和两份末次检查点的运行记录对应[前一个包](episode-stop-regression.json)。本轮从新包实际重跑的是 Lab58 双版本与故障检查，以及 Lab59 的全部 18 个停止练习设置。没有将先前整包重跑改记成新包重跑。

## 网页检查

- [普通版](lab58-version-browser-normal.json)与[分包版](lab58-version-browser-pages.json)各核对了正文显示的三段命令、版本提示及三种屏宽和字号。在 320、390、1280 像素宽度下，长命令允许在代码块内横向滚动，实查能滚到末尾，正文没有随之横向溢出。320、1280 的收藏和返回都回到刚才的段落。第 1102、1103、1112 节三个新入口均从搜索首项进入并取得焦点。
- 每版另用键盘走过 54 个控件设置和三次跨页跳转，表格、控件初始值和重放数值对回上批。最小对比度约 5.62∶1。六份浏览器下载文件都与本次 ZIP 的摘要相同。三次普通下载来自本地站点，三次分包下载在本地拦截预演 URL，以本次 ZIP 替代计划中的附件。第一版检查脚本曾把旧端口也当成固定内容，改为只替换本地服务器端口，并另断言完整目标地址。还修正截图路径拼接，重跑后两版各 12 份截图逐对同摘要。实际查看了普通 320 和 1280 命令画面、分包 390 命令画面及 320 搜索画面。
- [索引与公式](lab58-version-index.json)覆盖 554 个目录页和 555 个站点地图地址，9,517 个标题中新增 1 个，去掉它后其余层级摘要与上一轮相同。20,717 个公式节点中 4,193 个为行间公式，逐页 TeX 序列未变。[731 组搜索](lab58-version-search.json)两版命中集合和前十六位次序一致，35,768 个分值存在微小差异，最大约 4.55 × 10⁻¹²。
- [汇总](lab58-version-checked.json)核 637 项通过的测试、13,104 处正文站内链接，其中 10,204 处指向片段。两版均没有未定位目标。[普通 197 包](lab58-version-downloads.json)核 825 个相对文件引用，[分包 168 包](lab58-version-pages-downloads.json)核 561 个。29 个预定附件和 20 个历史包均核本地排除。两个站点分别从本地文件清单按需提供 [3,520](lab58-version-assets-normal.json) 与 [3,483](lab58-version-assets-pages.json) 项，逐件按 HTTP 内容和 Git 对象核对。分包站点含映射文件共计 800,882,208 字节，未制作可直接上传的目录。

复现参照[本地两版预览](speaker-split.md)及[上批说明](episode-stop.md)。本次本地缓存目录名为 `lab58-version-20261213`，端口为 4327 与 4328。索引脚本参数使用 `$work lab58-version episode-stop`，搜索脚本使用 `$work lab58-version`，其他报告和检查脚本使用本批前缀 lab58-version。两个解释器分别运行本批 pack.py，3.12.10 另跑 faults.py，均不开优化。打包时如需从旧件生成新包，才使用 --create。浏览器使用本批 [Python 驱动](lab58-version-browser.py)与[命令检查](lab58-version-browser.js)。最后执行 [check.py](lab58-version-check.py) 汇总。构建仍有大分块提示。未检验线上下载、远程发布包或公开站点。
