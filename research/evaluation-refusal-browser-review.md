# 1410 单页浏览器验收

2026-09-21，完成本次限定范围，未发现需要修改正文或样式的页面问题。专用会话 `llm0-refusal-qa` 已关闭；收藏恢复为未收藏，六份答案恢复关闭，复制核验临时输入框已移除。此结论不是全站或模型安全验收。

## 1. 环境与绑定

采用已读取的 `vercel:agent-browser` 和 `vercel:agent-browser-verify` 技能，通过已缓存的 `npx.cmd --offline --yes agent-browser@0.38.1` 操作。没有安装依赖、构建、启动或重启服务。只读确认 4295 监听 PID 62340，进程命令为 Vite preview、指定 `preview.config.mjs`、`127.0.0.1:4295`、`--strictPort`。

访问路径：`http://127.0.0.1:4295/llm-from-zero/zh-cn/course/14-evaluation-reliability/evaluating-refusal-and-instruction-boundaries`。

| 正式源文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `docs/zh-cn/course/14-evaluation-reliability/evaluating-refusal-and-instruction-boundaries.md` | 61,363 | `af7a0479bfdb5ae4e4d9b9d9d6458c33107352f8858791b13935cb443923a0c0` |
| `docs/zh-cn/course/14-evaluation-reliability/testing-robustness.md` | 67,529 | `99b83c01be09d846beaee777f1d57d6b376253451a80b65ffe0a30be293ab12d` |

上述源身份在操作前后均一致。1409 仅用于相关链接往返，未重新验收其正文。

原始记录：`research/evaluation-refusal-browser.json`，127,914 B，SHA256 `c53034edc7ef9f07642fe4b9a5b56ff8bfdd4c60f4c91b14dfcf4372b64881ba`。包含 100 条环境、浏览器及最终身份命令的实际返回，含失败记录；另含截图身份和亲看说明。首次全页交互快照被工具截断，其返回原样保留，未声称保存了未截断的完整快照。随后使用限定 DOM 清单与局部搜索快照完成检查，未反复抓取巨型 DOM。

## 2. 页面、公式和答案

| 检查 | 实际结果 |
| --- | --- |
| 1440×1000 桌面 | 首屏标题、先修、正文、侧栏与阅读导航正常；根元素 clientWidth/scrollWidth 均为 1440 |
| 390×844 窄屏 | 首屏自然换行，根元素 clientWidth/scrollWidth 均为 390；这是桌面浏览器窄视口，不是物理触屏测试 |
| 内容数量 | 40 个 KaTeX 公式、8 个显示式、6 个 details、12 张表、14 个代码块和 14 个复制按钮，与本次正式源预期相符 |
| 全部公式 | 桌面六答案实际展开后及窄屏展开状态，所有公式矩形宽高均为正；无 `.katex-error`，无框架错误覆盖层 |
| 答案 | 桌面六个 summary 逐一真实 click，六份均打开且有正高度；窄屏保留全开并对第一题实际关闭、再打开。刷新与最终导航后六份均关闭 |

本次没有靠程序设置 `details.open=true` 代替答案点击。

## 3. 实际较宽内容的键盘横移

桌面 12 表、8 显示式、14 代码容器均无实际横向溢出。窄屏逐个读取这 34 个容器，实际较宽的共 15 个：表 1；显示式 1、2、3、4；代码 2、3、4、5、6、7、9、10、11、13。均带可聚焦入口和 `overflow-x:auto`，且都已通过真实 click 后按 ArrowRight 产生横移。

| 窄屏容器，按正文同类出现顺序编号 | clientWidth / scrollWidth（px） | 最终有证据的横移（px） |
| --- | --- | --- |
| 表 1 | 342 / 401 | 首次 40，第二次方向键到 59，达到右端 |
| 显示式 1、2、3、4 | 342 / 422、384、344、434 | 40、40、2、40 |
| 代码 2、3、4、5、6、7 | 390 / 449、440、455、446、446、467 | 各 40 |
| 代码 9 | 390 / 467 | 首次检查为 0；重新竖向定位并真实 click/ArrowRight 后为 40 |
| 代码 10、11、13 | 390 / 427、457、493 | 37、40、40 |

没有用程序赋值 `scrollLeft` 达成这些成功结果。程序只用于竖向定位、临时元素 ID 和只读测量。局部内容在横移后左侧被裁在容器内属于所记录的滚动位置，不能据截图把它误判为整页丢字；也没有宣称每个容器都拖到了最右端，只有表 1 另核到右端。

代码 9 的首次命令虽然返回成功，随后 DOM 读数没有移动，因此未将其计成通过。重定位到距视口顶部约 160 px 后，第二次真实 click/ArrowRight 的焦点是该 PRE，`scrollLeft=40`，闭合这一项。

## 4. 复制、导航、搜索与恢复

- §7 的长 JSON 是第 13 个代码块。将按钮竖向定位到约 y=172，避开顶部遮挡，再实际 click。单独 DOM 检查观察到 `class="copy copied"`；截屏时瞬时反馈已经结束，截图仅证明该位置和代码显示，不冒称图中仍有反馈。
- 实际创建一个临时 textarea，真实 click 后按 Ctrl+V。粘贴内容 887 个字符，逐字符等于该代码块的 DOM 文本，也等于从正式 Markdown 第二个 JSON 围栏读取的内容（CRLF 规范为 LF，去掉围栏前分隔换行）。没有执行 JSON 内容，没有调用 `clipboard-read` API。临时框随后移除，最终数量为 0。其余 13 个复制按钮仅核共享结构，没有重复实际复制。
- 真实点击 1410“相关讲解与实验”里的“换一种问法，还能不能答对”，确认 1409 URL 与 h1；再真实点击 1409 的“拒答、服从与安全怎样一起评”相关链接返回。定位依据是页面实际存在的链接文字和 href。
- 初始“收藏本篇”且 `aria-pressed=false`；真实点击收藏，reload 后为“已收藏”且 true；真实点击取消，最终再次核为 false。
- 只输入一次完整标题“拒答、服从与安全怎样一起评”。搜索结果首项出现该标题，真实点击其链接，弹层关闭，回到正确 1410 标题锚点。没有进行额外关键词矩阵或全文性能测试。
- 单次搜索资源观察保留在原始记录：资源时长约 561.2 ms，encodedBodySize 4,389,767 B，decodedBodySize 17,799,087 B。它不是端到端可用时间、网络原因归因、负载测试或稳定性能结论。
- 会话收尾 `console` 与 `errors` 返回均为空，最终页面没有错误覆盖层；`close` 返回 Browser closed。

## 5. 保留的工具失败与范围

第一次六个 summary 点击使用带数字值的属性选择器，Windows `.cmd` 参数过程剥掉内层引号，六次均返回 Element not found，没有展开答案。后来给已观察到的 summary 临时 ID，再逐项真实点击成功；这些 ID 只存在浏览器页面，没有改源文件。

搜索打开后首次限定 `[role=dialog]` 的快照未匹配。本页实际输入是 `#localsearch-input`、容器是 `.VPLocalSearchBox`；读实际 DOM 后采用它们继续，未再次提交搜索词。这是定位假设失败，非页面搜索失败。

没有为工具问题重启预览或浏览器，没有重复已知的 Out-String 挂起方式。所有复杂 JS 经 `eval --stdin` 传入，没有通过含 `>` 的命令行代码引发仓库临时重定向文件。DOM 辅助与真实输入分别记录，没有声称这些操作来自物理手机。

未测：其他浏览器/主题/设备、外部论文链接、全站搜索覆盖、模型回答、服务或 Lab、统计指标、代码块执行、真实权限或全面安全能力。本文只接收本次两视口的新页功能。

## 6. 六张截图与亲看范围

以下六图均已用 `view_image` 实际查看，无额外截图。图片内容与本次操作状态相符，未发现需要修改的布局问题。

| `research/screenshots/` 下文件 | 字节 | SHA256 | 范围 |
| --- | ---: | --- | --- |
| `evaluation-refusal-desktop-top.png` | 225,003 | `fa59a364b136bf4d162ef3704957e2f12e35eacb4b4cfc2385253bba90c2a553` | 桌面首屏、标题、正文与导航 |
| `evaluation-refusal-desktop-answer.png` | 232,555 | `3a44e87e770e5602dd79c231e526deaf348a2a4f4bf4c985bdfafa86cd060dc6` | 练习 4 实际展开、分数显示式及完整局部答案 |
| `evaluation-refusal-mobile-top.png` | 59,143 | `ef5d30bb75d1b7b155935ec9bf0b0485ddec43cdd7c81feff1b3ad72b36aa353` | 390 宽首屏换行 |
| `evaluation-refusal-mobile-table.png` | 51,113 | `0ea4edf2559399dc0a538cfd72a21359602ee35ad8fa6f2c3cc501b96c999335` | 表 1 方向键滚到右端 |
| `evaluation-refusal-mobile-formula.png` | 70,136 | `d1743ca3b9b005ac532c5e8a4fc5ff1118b3a5379c494df3c60b95bad87c391d` | §5.3，第一式处于已测横移 40 px 状态 |
| `evaluation-refusal-mobile-copy.png` | 41,656 | `e8d390cee60dc6086bdaec2f299d52a23e900a98e529e2ff966911bc8225d251` | §7 JSON 和复制按钮位置；代码保持此前横移状态 |

完成本报告后停止写入本次 QA 文件。没有改正文、样式、配置、实验或 Git。
