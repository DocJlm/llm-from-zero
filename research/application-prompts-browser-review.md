# 1502 单页浏览器验收

2026-09-21。目标“把任务说明、例子和资料放对位置”的有限网页验收完成：所列功能通过，未发现需要修改正文或样式的问题。完成后已关闭专属浏览器会话，停止新任务，交 root 接收迁移。

## 环境与源身份

本轮核读 agent-browser / agent-browser-verify 技能，使用缓存 `agent-browser@0.38.1`、offline npx 和专属 session `llm0-app-prompts-qa`。只读确认 `127.0.0.1:4295` 由既有 PID 62340 监听，命令仍为 `node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4295 --strictPort`。没有安装依赖、启停预览、另起服务或构建。

目标 URL：`http://127.0.0.1:4295/llm-from-zero/zh-cn/course/15-applications/organizing-prompts`。分别检查 1440×1000 和 390×844，后者是桌面浏览器视口，不能称为物理手机验收。两份正式源在前后读取中身份相同：

| 源文件 | 字节数 | SHA-256 |
|---|---:|---|
| `docs/zh-cn/course/15-applications/organizing-prompts.md` | 85,097 | `e2926d6d470523e9d7bc76307ca55f1d0ac4ca91f6c2706c7a0fc7efa1532d15` |
| `docs/zh-cn/course/15-applications/application-client.md` | 64,567 | `ac31e1fb4b7e8cd295c99f70f21eee6ee29d517cd62a6d620b89a2628906e97e` |

## 正文、公式与答案

桌面逐一真实点击全部六个“展开详解”，随后 DOM 中六项 open 均为 true。窄屏继承打开状态，实际将第六题折叠，读到前五 true、最后 false，再点击展开。收尾刷新后六项恢复关闭。

两种宽度均读取完整 70 个 KaTeX 元素的宽、高，全部为正；其中显示公式 9 个，KaTeX error 为 0，未发现错误 overlay。根元素 clientWidth/scrollWidth 分别为 1440/1440、390/390，无整页横向溢出。代码长行/宽表的内容裁切发生在可滚动容器内，不视作根页面溢出。

实际 DOM 有 22 表、20 个普通 fenced 代码块：15 text、3 JSON、2 PowerShell，每个都有共享复制按钮。没有 Mermaid，也没有额外图定义 details；六个 details 就是六道练习答案。未运行代码块或 Lab。

## 全部实际超宽容器的键盘横移

只读枚举 `.vp-doc` 内 table、显示公式和 pre 的实际 scrollWidth，按真实超宽项逐一 click 后按 ArrowRight，再读取 scrollLeft；没有赋值 scrollLeft。以下是实际测得的位移，不宣称所有长代码都已经逐字滚到右端。

桌面共有六个超宽 pre：

| 内容 | clientWidth / scrollWidth | 实际 scrollLeft 前后 |
|---|---|---|
| 完整 V0 JSON | 688 / 2642 | 0 → 40 |
| D1 四行演示 | 688 / 822 | 0 → 40 |
| D2 四行演示 | 688 / 1040 | 0 → 40 |
| 完整 V1 JSON | 688 / 4995 | 0 → 40 |
| 完整 V2 JSON | 688 / 7491 | 首次 0 → 0；一次有限重新定位后 40 → 80 |
| 组装 CLI 命令 | 688 / 726 | 0 → 38（到右端） |

V2 的首次 click/ArrowRight 虽然 CLI 返回成功，但没有测到位移，原记录保留，不按成功计。该容器随后在窄屏已从 0 移到 40；回到桌面将它竖直定位到屏幕中央，再真实点击与按键，测得 40 → 80，activeElement 是该 pre。由这一次回核确认桌面可操作；没有归因为页面故障，也没有反复重试全套。

窄屏共有 18 个超宽项（13 pre、3 显示公式、2 表），全部真实按键位移成立：

| 内容 | clientWidth / scrollWidth | scrollLeft 前后 |
|---|---|---|
| 开场 C01 卡片 text | 390 / 579 | 0 → 40 |
| §1 完整问题 text | 390 / 579 | 0 → 40 |
| §1 求导/代入显示式 | 342 / 347 | 0 → 5 |
| 完整 V0 JSON | 390 / 2642 | 40 → 80 |
| V0 展开文本 | 390 / 579 | 0 → 40 |
| D1 演示 | 390 / 822 | 40 → 80 |
| D2 演示 | 390 / 1040 | 40 → 80 |
| 完整 V1 JSON | 390 / 4995 | 40 → 80 |
| 完整 V2 JSON | 390 / 7491 | 0 → 40 |
| V0/V1/V2 示范数量表 | 342 / 401 | 0 → 40 |
| 三条件分布显示式 | 342 / 354 | 0 → 12 |
| §4 保存/请求/判定流程 text | 390 / 401 | 0 → 11 |
| §5 计划/剩余预算显示式 | 342 / 344 | 0 → 2 |
| unittest 命令 | 390 / 641 | 0 → 40 |
| 组装 CLI 命令 | 390 / 726 | 38 → 78 |
| §8 三版实际长度表 | 342 / 401 | 0 → 40 |
| 练习1 C01 text | 390 / 579 | 0 → 40 |
| 练习1 完整问题 text | 390 / 560 | 0 → 40 |

未超宽的其余表/式/代码没有虚构横移操作。窄屏表截图为实际右移 40 像素后的状态，左右裁切是有限容器的当前位置，不意味着全表信息被删除。

## 复制、导航、搜索与收藏

选择 §2 第一份完整 V0 JSON。竖直定位让复制按钮处于 sticky 区域下方，真实点击后读到 class=`copy copied`。随后增加有标签的临时 textarea，真实点击并按 Control+V；得到的 416 个 UTF-16 字符与 DOM code 内容、正式源代码体均精确相等。源比较仅把 CRLF 统一为 LF，并按代码围栏提取代码体，不包含闭合围栏前的文件排版换行。没有预填 textarea、调用 clipboard-read、执行 JSON 或运行模型。临时框已移除。

真实导航使用可见文字链接完成 1502 相关讲解 → 1501，核到正确 URL/h1，再点击 1501 新增的 1502 相关讲解返回。未重新测试 1501 正文功能。

只做一遍完整标题搜索：输入“把任务说明、例子和资料放对位置”，搜索结果首项为本章；真实点击首项标题后回到本章标题锚点，搜索框关闭。没有追加搜索负载或性能统计。

收藏本篇由 false 真实点击到收藏，刷新后读到“已收藏”/aria-pressed=true，再真实点击取消。收尾为“收藏本篇”/false、六答案关闭、临时 DOM 数量 0。没有留下本次测试书签。

## 原始记录、限制与收尾

`research/application-prompts-browser.json` 保存 113 项原始操作/最终身份结果（112 个顺序记录及单列的最终身份读取），包含实际失败和限制：初始 `.VPDoc` scoped snapshot 仍返回过长内容，被工具截断。它只用于定位，完整计数、尺寸和状态来自后续有限 DOM 查询；没有把截断 snapshot 当成全文证据。桌面 V2 首次无位移与一次有限回核也保留。

DOM 辅助仅用于有限状态/几何读取、临时定位 ID、竖直定位、粘贴框与清理。真实展开、横移、复制、粘贴、导航、搜索结果、收藏均通过交互完成。没有程序设置横向位置。记录整理时未触碰正文、样式或其它实验文件。

`console` 与 `errors` 输出均为空，最终 KaTeX error 为 0。专属 session 已成功 close，预览没有启停。范围只限本页和指定的新导航；未检验全部外链、其他浏览器、物理触屏、所有课程或科学结论，也未运行 Lab84、测试、API、模型、tokenizer、构建、统计或旧性能 probe。完整内容审稿是另份已冻结记录，网页通过不能替代那些研究/实验边界。

## 六张截图

以下六图均已亲自通过本地 image viewer 查看：桌面首屏检查标题/导航/正文排版，桌面答案检查实际展开的练习6，窄屏首屏检查换行，窄屏表检查实际局部横移，复制图检查所选 V0 和真实粘贴框，搜索图检查本章标题结果。代码长行在图片中局部裁切与已测容器横移状态相符；截图不是逐个公式/全文内容的替代证据。

| 截图（`research/screenshots/`） | 字节 | SHA-256 |
|---|---:|---|
| `application-prompts-desktop-top.png` | 222143 | `44d5c56ee095372f5d3a86c180f805326ef36f950fa765638b486dfa222a9861` |
| `application-prompts-desktop-answer.png` | 230931 | `fa443fb6c2b18b732023625dfb8207cbda896fc6d0ffedcc51f51a649204efed` |
| `application-prompts-mobile-top.png` | 56304 | `3eceda43b9f5f07e32bb0772606af84aa9ea52a90ed3cf7f5b661983cabd951e` |
| `application-prompts-mobile-table.png` | 59518 | `b898ca9d5e9d0d6334e9df98f3b8ad9daa1e128cad59475c34c2319650c61dc3` |
| `application-prompts-mobile-copy.png` | 32815 | `f6d73dc142b4ae7c33697dd2471e3b8cfde5cca9fb8dc73798c1637e28e415bc` |
| `application-prompts-mobile-search.png` | 80883 | `12320e5889a379815cf6e9418a6689aee1856e6691712e449759ef5fe9c50495` |

本报告与原始记录封版后停止写入，不再浏览或推进后续章节。
