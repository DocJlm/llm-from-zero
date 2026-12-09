# 两份看起来一样的文件，交给别人后为什么不同

2026-12-10。复核[第 207 节记录本](../../docs/zh-cn/course/02-computer-python/classes-and-objects.md)、[第 208 节 Git 练习](../../docs/zh-cn/course/02-computer-python/git-and-reading-projects.md)与 [Lab02 参数计数](../../docs/zh-cn/labs/count-model-parameters.md)。使用 Windows、Python 3.13.7、Git 2.47.0.windows.2。新建的临时项目均未连接远程。下面的模型数字来自计数程序，没有分配权重或训练模型。

## 先试一次检查能否发现错误

[脚本](./part02-book-checks.py)从 `85fa2ccaa` 和当前章节分别提取三个检查程序与其依赖。每版运行 21 次，包括 3 个原样程序和 4 个只存在于临时目录的错误变体，各以普通、`-O`、`-OO` 三种方式执行。[记录](./part02-book-checks.json)保留了标准输出、错误末行和退出码。

| 故意引入的错误 | 旧版遗漏次数 | 修订后如何识别 |
| --- | ---: | --- |
| 拒绝重复编号之前先改掉旧成绩 | 2 | 比较整本记录的快照，三种模式均报错 |
| 查询直接返回内部字典 | 2 | 修改查询结果后原成绩改变，三种模式均报错 |
| 查询只复制外层字典 | 3 | 追加备注后原列表跟着变，三种模式均报错 |
| 用两次比例的平均值代替总比例 | 2 | 普通模式断言失败，优化模式提前说明检查已关闭 |

旧检查在 12 次故障中漏过 9 次。修订版中有 10 次检出故障，另 2 次拒绝在断言关闭时运行。原样的统计检查在两种优化模式下也会拒绝执行。这个区分沿用[第 206 节的对照](./part02-assert-reread.md)。所有运行都在指明的版本和输入范围内。

## 一条记录，三个位置

先用 [PowerShell 与 Git 流程](./part02-workflow.py)中的 `version_control` 跑通教学顺序。仓库跟踪七个文件，先在 README 上复现两段不同的修改，再用题数实验核对撤回暂存之后工作区干净。切换到百分比分支能看到 60.0%，回到主分支仍是 0.6。最后试空输入，恢复样例后无未提交改动。没有重跑同一文件中的依赖安装等其他章节流程。

[独立验证](./part02-git.py)另建八个仓库，第一条题数分别取 10 或 12，其他三条固定为 10。最近提交、暂存区和工作区三处共有八种组合。每种组合都分别检查编辑、暂存、撤回暂存和提交。无待提交改动时普通提交返回 1，界面禁用对应按钮。验证依据包括 [Git 的短状态](https://git-scm.com/docs/git-status)、[三种差异](https://git-scm.com/docs/git-diff)、[冒号路径](https://git-scm.com/docs/gitrevisions)和[恢复目标](https://git-scm.com/docs/git-restore)。

[结果](./part02-git.json)中最容易错的是 10、12、10。磁盘文件和原提交内容完全一样，暂存区多了两题。工作区脚本输出 0.6，四条断言也会通过，因为检查程序自己构造了另外两次练习。提交后，从 HEAD 逐件取出七个文件到空目录，运行同一份报告得到 0.5714285714285714。磁盘上的未暂存版本仍得到 0.6。[网页逻辑测试](../../tests/git-versions.test.mjs)逐项对照了真实 Git 和 Python 输出。

## 合并成功，还有哪一步没做

两条分支各改一处。[合并实验脚本](./part02-git-merge.py)直接从[前四个实验包](../../docs/public/labs/first-four-labs/first-four-labs.zip)取出计数器，与[仓库源码](../../labs/02-model-budget/count_model.py)逐字节比对后运行。命令和 `shape.py` 均从第 208 节提取。用 [Git 的合并前暂停选项](https://git-scm.com/docs/git-merge)保留检查机会，在暂未提交时读取 HEAD、MERGE_HEAD 和暂存差异。

| 所处位置 | 宽度 | 头数 | 每头维度 | 参数总数 |
| --- | ---: | ---: | ---: | ---: |
| 共同起点 | 512 | 8 | 64 | 70,426,624 |
| wider | 528 | 8 | 66 | 72,829,824 |
| main | 512 | 32 | 16 | 70,426,624 |
| 自动合并待提交 | 528 | 32 | 无法整除 | 拒绝计数 |
| 调整后及提交后 | 576 | 32 | 18 | 80,113,152 |

[实际记录](./part02-git-merge.json)显示 Git 未列出冲突文件，但 Python 拒绝 528 除以 32 的组合。修正后提交有两个父提交。修改前后分别数参数，能看清为保持头数而换宽度的代价。576 只是本例的一种选择。另运行 `python -B -X utf8 labs/02-model-budget/test_count_model.py`，已有 5 项测试通过。

## 阅读依据与验证范围

[版本控制九份译本](../reading/easy-vibe-git-20261210.jsonl)逐篇读到术语表末行，[对照记录](../reading/easy-vibe-git-20261210.json)核查版本、命令示例和重复行。关于拉取方式、上游跟踪和携带未提交编辑的条件，另看 [pull](https://git-scm.com/docs/git-pull)、[push](https://git-scm.com/docs/git-push) 和 [switch](https://git-scm.com/docs/git-switch) 的对应段落。没有操作上游模拟器、照抄团队流程或创建上游练习中的远端。

[编辑器九份译本](../reading/easy-vibe-ide-20261210.jsonl)读至帮助菜单，包含内联脚本。忽略首尾空白、空行和整行注释后，简中及九份译文的脚本摘要相同。只看配图引用和组件调用，未试用编辑器或虚拟商店。核对 [Python 解释器选择](https://code.visualstudio.com/docs/python/python-tutorial)和[内置 JavaScript 功能](https://code.visualstudio.com/docs/languages/javascript)的相关说明。

[同名文件实验](../reading/easy-vibe-ide-20261210.json)从[第 202 节](../../docs/zh-cn/course/02-computer-python/python-install-environments.md)取出解释器检查命令及示例。甲、乙目录各建一套无 pip 的虚拟环境，均来自同一个 Python。两个 `sys.prefix != sys.base_prefix` 均为真，路径不同。交叉改变解释器、脚本和工作目录，八次运行中只要选择甲的加法脚本就得到 5，乙的乘法脚本就得到 6。实验一直用脚本绝对路径，无法据此断定依赖版本与工作目录对其他项目没有影响。

两组资料保留 18 条译本映射，未为翻译新增原文通读计数。[固定清单](../reading-audit-20261108/text-queue.json)仍有 1,026 个路径待核。

## 读者界面

1. `f1e8e31b9` 的[常规构建](./part02-git-build.json)完成，[两页代码块](./part02-git-render.json)匹配。首次[浏览器记录](./part02-git-browser.json)在三个模拟视口各检查 17 次，覆盖全部八种状态。查看六张截图时发现根元素字号固定，阅读设置没有带动交互增大。
2. `865d8e1a5` 的[常规构建](./part02-git-merge-build.json)通过。[成品检查](./part02-git-merge-render.json)核对第 207 节、第 208 节和 Lab02 共 58 个代码块、509 个目录页、12,049 处正文站内链接、2,011 条来源记录与 9,128 个搜索定位点。[浏览器复跑](./part02-git-merge-browser.json)在 320 深色、360 和 1,280 浅色各查 19 次，含搜索进入、点击与键盘、字号切换、刷新和 Lab02 往返跳转。又检查六张截图，发现[大字号下的两个分母换行](../../output/playwright/part02-git-merge/committed-1280.png)。
3. 将组件中数字对设为不换行，窄容器让两份报告合占一整行，最窄时让两组标签与数字上下排列。[复查脚本](./part02-git-fit.py)通过[浏览器代码](./part02-git-fit.js)测量文字行数、元素边界、整页与控件溢出。对比宽度 320、360、390、430、540、768、1,024、1,280，字号 16 到 22，深浅两种主题，提交前后两种状态。每版 224 组。[修订前](./part02-git-fit-before.json)有 28 组分数换行，4 组提交按钮文字换行。[修订后](./part02-git-fit-after.json)三项均未发现问题。复看新版六张最大字号截图，包括 [320 深色](../../output/playwright/part02-git-fit/dark-320.png)和[桌面浅色](../../output/playwright/part02-git-fit/light-1280.png)。模拟尺寸只覆盖指定主题、字体、字号和视口，未代替真机测试。
4. `9175f21f5` 的[新分包预演](./part02-git-fit-build.json)和 [579 项测试](./part02-git-fit-test.json)通过。常规构建与预演均有大分块提示。[对照脚本](./part02-git-pages.py)先查两版的站点与打包输入，仅 [GitVersions.vue](../../docs/.vitepress/theme/components/GitVersions.vue) 的样式部分变化，随后复核目录、三页代码、索引和下载。[跨构建结果](./part02-git-pages.json)显示两版 9,128 个搜索定位点一致，148 个当前 ZIP 的 SHA-256 均已与原本地下载记录比较。分包预演有 5,832 个文件、767,594,151 字节。119 个包留站内，29 个同仓库附件只在本地准备，20 个历史包仍按[上次分包规则](./pages-rehearsal.md)处理。未上传附件、建标签或上线。未把本地文件比较当成公网下载。

## 复跑入口

在仓库根目录使用 Python 3.13.7、Git for Windows 和 PowerShell 7。检查运行时会在本地临时目录创建仓库和环境。对旧版示例的验证需要本地 Git 中存在 `85fa2ccaa` 的源文件。保留已测版本证据时请使用单独的复核副本。

```powershell
python -B -X utf8 research/first-edition-review/part02-book-checks.py
python -B -X utf8 research/first-edition-review/part02-git.py
python -B -X utf8 research/first-edition-review/part02-git-merge.py
python -B -X utf8 labs/02-model-budget/test_count_model.py
npm.cmd test
```

网页对照使用 `865d8e1a5` 的普通 `npm run build` 和 `9175f21f5` 的 `npm run stage:pages -- first-edition-rehearsal`，端口分别为 4267 和 4268，均限回环地址。成品预览参数见[预演说明](./pages-rehearsal.md)。把本机 Playwright CLI 的 JS 文件绝对路径放在检查脚本第一个参数。普通构建使用 `part02-git-browser.py` 加 `--merge` 及 `part02-git-fit.py` 加 `--before`，分包版使用后者加 `--after`。先保存对应实际构建和测试记录，再以 `part02-git-render.py --merge` 检查常规成品，最后给 `part02-git-pages.py` 传入新分包输出目录（含 pages、release 和 manifest.json）。这些命令比较特定版本的输入，不得给新结果贴旧提交号。
