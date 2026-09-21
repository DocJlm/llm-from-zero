# 1406 / 1407 有界网页验收

本次只验收两张新增页面的显示与约定交互。未发现需要修改正文或样式的问题。使用 `agent-browser@0.38.1` 的独立会话 `llm0-judges-evidence-qa`，完成后已关闭。全部 131 条 CLI 原始操作及失败输出保留在 `research/evaluation-judges-evidence-browser.json`；不是 131 项互相独立的测试。

## 身份与环境

已完整读取本次 `agent-browser`、`agent-browser-verify` 技能。只读确认原 preview PID 62340 的命令为 `node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4295 --strictPort`，监听 `127.0.0.1:4295`。没有重启、构建、安装依赖或改源文件。根任务的生产构建结果不计作本次执行。

| 正式源文件 | 磁盘字节 | SHA-256 |
| --- | ---: | --- |
| `docs/zh-cn/course/14-evaluation-reliability/checking-model-judges.md` | 67,807 | `75cf070287ea18d4a54c360f1c5a437dbb5875f063f2a5335ec42b4e04275f83` |
| `docs/zh-cn/course/14-evaluation-reliability/checking-answer-evidence.md` | 66,217 | `d697e85ae73e80c6bddbe8492034333dbbbb344e62219ecb4f1dd86ca28f60d0` |

对应路径在 `http://127.0.0.1:4295/llm-from-zero/zh-cn/course/14-evaluation-reliability/` 下。视口为 1440×1000、390×844；这是浏览器视口检查，不是物理手机触屏测试。

## 实际页面结果

| 页面 | 数学 / 显示式 | 答案 | 表格 | 代码块 |
| --- | ---: | ---: | ---: | ---: |
| 1406 | 42 / 6 | 6 | 14 | 5 |
| 1407 | 108 / 18 | 6 | 19 | 1（YAML） |

四次全页 DOM 测量分别记录在操作 12、17、74、78：每页桌面与窄屏的全部公式均含 MathML 和 HTML，显示尺寸为正，没有 `.katex-error`。每页桌面实际逐个点击六个 `summary` 展开答案，随后核全部答案正文及公式尺寸；转为窄屏后保留展开状态，并各真实关闭、再打开第一题。没有以设置 `open=true` 代替桌面点击。

两页桌面的 document 宽均为 1440，窄屏为 390，没有整页横向溢出。窄屏文章栏 `clientWidth=342`、`scrollWidth=366`，原因是代码块采用 x=0 至390的通栏展示；document 仍为390，不能把这个文章栏数值单独判成整页溢出。首屏、正文换行与代表公式截图均已亲自查看。

实际超宽容器如下，编号均按该页同类 DOM 从1开始：

| 页面 / 类型 | 窄屏实际超宽编号 | 实际方向键后 `scrollLeft` |
| --- | --- | --- |
| 1406 表 | 6、7、8、12 | 各40 |
| 1406 代码 | 2、3、4、5 | 各40 |
| 1406 显示式 | 5，LCWR式 | 40；之后单独程序滚至右端112 |
| 1407 表 | 3、10 | 各40 |
| 1407 代码 | 1 | 40 |
| 1407 显示式 | 8、9 | 31（到右端）、40 |

以上都先真实点击容器，再发 `ArrowRight`。1406 第5代码块首个观测仍为0，再聚焦并按方向键后确认40；没有删除首个观测。唯一另用程序设置 `scrollLeft` 的是1406 LCWR式右端截图，未冒称由触屏或方向键到达右端。桌面全量检查发现仅1406第3代码块超宽（688/1078）；该块的交互在窄屏实际验证，没有另做一次桌面键盘重测。全部实际超宽元素均有局部 `overflow-x:auto` 与可聚焦入口，未要求读者拖动整页。

## 复制、导航、搜索与收藏

每页各选一处代码实际点击复制按钮，随后读取到按钮类 `copy copied`。1406采用完整 E07 JSON（1035个字符），1407采用人工证据记录 YAML（493个字符）；1406在改变核验方式后再次点击了同一复制按钮。最初通过 `navigator.clipboard.readText()` 和 CLI `clipboard read` 都受到浏览器读取权限拒绝；没有更改权限或据此判定页面复制失败。

最终核验办法是在页面临时加入一个文本框，实际点击并发 `Control+V`，再读取粘贴文本与原 `pre code.textContent` 比较，两处均逐字符完全相等；临时框随后移除，最终确认没有遗留。没有执行这些代码块。截图只展示代码阅读区域，复制反馈的证据是原始 DOM 类记录，内容证据是实际粘贴结果。

已真实点击以下约定路径，逐项记录目标 URL：1406相关→1407；1407先修→1406；1406先修→1405；1405相关→1406；站点标题→首页。1405只作为此次导航邻页，没有重复验收其公式或内容。

从首页只查询一次完整标题“一段流畅答案里，哪些句子有证据”，出现对应结果，实际点击首项回到1407标题锚点。没有扩展搜索词矩阵，也没有测下载或可用耗时。

1407从“收藏本篇”实际切换为“已收藏”，刷新后仍为“已收藏”，随后实际取消，恢复“收藏本篇”。真实存储键 `llm0-favorites-v1` 最终为 `[]`。首次探测误用了无版本键 `llm0-favorites`，得到 `null`；后续通过读取现有键纠正，原记录保留，未把这个 null 作为收藏失败。临时会话中的阅读进度自然更新，不冒称把所有访问历史复原。

末尾 `console`、`errors` 输出均为空，浏览器会话关闭成功。

## 失败与实际截图范围

原始记录保留四条非零退出：操作45的顶层变量重复声明、47的顶层 await 写法错误，以及51、57的剪贴板读权限拒绝。前两项属于检查脚本包装问题，改用独立 IIFE；后两项通过真实粘贴核内容解决。没有掩盖为页面成功日志，也没有因这些工具问题重启 preview。

共8张图，均已经本人通过图像工具实际查看；文件字节与完整 SHA-256 在 JSON 的 `screenshots` 中：

| 截图文件（均在 `research/screenshots/`） | 实际覆盖 |
| --- | --- |
| `evaluation-judges-evidence-1406-desktop-top.png` | 桌面标题、先修、开场与侧栏 |
| `evaluation-judges-evidence-1406-mobile-top.png` | 窄屏首屏、标题和段落换行 |
| `evaluation-judges-evidence-1406-mobile-math.png` | LCWR式局部滚动的右端；程序到达右端已单列 |
| `evaluation-judges-evidence-1406-mobile-copy.png` | 长JSON的局部阅读区域；文件名虽含copy，图中没有复制反馈 |
| `evaluation-judges-evidence-1407-desktop-top.png` | 桌面开场、C01材料和段落 |
| `evaluation-judges-evidence-1407-mobile-top.png` | 窄屏标题、开场、材料换行 |
| `evaluation-judges-evidence-1407-mobile-copy.png` | 横滚40后的YAML区域；复制反馈不由图中图标单独证明 |
| `evaluation-judges-evidence-mobile-search.png` | 完整标题搜索的结果列表，截图后已真实点首项 |

## 未覆盖边界

这是两张新页的局部功能接收。未检查所有外链、所有复制按钮、多浏览器或真实设备；未测性能、缓存和并发；未运行模型/API、旧Lab、统计、页面代码块；未重新构建或把公式渲染检查说成数学推导复证。只有代表截图经视觉查看，全页其余尺寸与元素计数来自已保存的DOM测量。源文件及构建保持不变，未提出额外全站验收。
