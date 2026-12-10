# 能离线读讲义，能不能生成摘要

2026-12-10。固定 easy-vibe 快照中，同一路径的语言版本有两套讲义。PWA 简中稿 232 行，扩展简中稿 209 行。英文稿分别有 681 和 503 行。本次完整阅读两份英文 Markdown，包括示例代码、提示中的交付要求、验收步骤与文末参考目录。英文稿中的图只读取图注和链接。两个主题另有八种语言，各自按选段映射到英文异版。旧简中全文记录保留在 [root-27](easy-vibe-root-27.jsonl)，逐份行号、文件身份与观察见[本批台账](easy-vibe-browser-editions-20261210.jsonl)。[PWA 英文固定原文](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/cross-platform/pwa-local-app/index.md) · [扩展英文固定原文](https://github.com/datawhalechina/easy-vibe/blob/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/en/stage-3/cross-platform/browser-ai-extension/index.md)

## 关掉来源服务器之后

英文农场练习把资源缓存、25 分钟后的奖励以及本机保存的菜地连成一次操作。简中稿另要求清空后导入备份，再检查恢复结果。为了检验“重开后仍能读”究竟说明什么，另做了只有一页讲义、一份词汇表的本地实验。所有网络响应都设 HTTP `no-store`。服务工作线程只显式缓存两个地址，另一个普通页面在工作线程的作用范围之外。

| 实际操作 | 观察 |
| --- | --- |
| 在线打开普通页和讲义，等待工作线程接管 | 普通页返回 200。首次加载的讲义来自服务器，缓存中随后可列出讲义和词汇表。页码写为 7。 |
| 真正停止 HTTP 服务，核对 TCP 端口拒绝连接，从空白页重新进入讲义 | 导航由工作线程响应，状态为 200。词汇表返回第 2 版，页码仍为 7。只在服务器上的资源读取失败。 |
| 离线把页码改为 8，再从 Cache Storage 删除词汇表 | 同一张词汇表随即读取失败。重新加载讲义后仍可读回页码 8。之前成功打开过的普通页也无法重新访问。 |

这组操作分别检查资料是否缓存、页码是否保存、某项请求是否仍需服务。Chrome 158 的这个临时会话中，页面有 Summarizer 函数，查询状态返回 unavailable，普通网页的服务工作线程没有这个全局对象。没有创建模型会话或生成摘要，实验也未安装桌面 PWA。本书在 [Gemini 家族专题](../../docs/zh-cn/models/gemini.md#nano-readiness)用这一区别解释端侧推理。[实测与版本](cross-platform-offline-20261210.json) · [Chrome 摘要文档](https://developer.chrome.com/docs/ai/summarizer-api)

另核两句有版本条件的指引。WebKit 在 iOS/iPadOS 16.4 已支持符合条件的第三方浏览器提供“添加到主屏幕”。Lighthouse 12.0 发布说明明确移除了 PWA 审计类别。不能把旧界面中的得分项作为今天的离线验收。本批没有操作 iPhone 或生成 Lighthouse 报告。[WebKit 的入口条件](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/) · [Lighthouse 12.0 发布说明](https://github.com/GoogleChrome/lighthouse/releases/tag/v12.0.0)

## 回复是在调用模型之前丢的

扩展英文稿先由内容脚本回复一个带正文、标题和 URL 的对象，再在后台用数组解构读取回复。使用独立临时配置和 Chromium 145 测试版，只给本机回环页装入自编的小扩展。内容脚本回复固定的课堂例子，无需读取用户页面。两次走真实的 `chrome.tabs.sendMessage`，直接接收时取得对象及其中的 `12 / 9 / 6`，按数组解构时得到 `TypeError`。到这一步可以定位消息接收问题，尚未用到模型或密钥。[扩展消息实验](cross-platform-message-20261210.json) · [官方消息合同](https://developer.chrome.com/docs/extensions/develop/concepts/messaging)

该稿还用 `readily-available` 判断是否可用。把官方文档列出的四个状态分别代入这条相等比较，四次均为假，包括真正表示可用的 `available`。这是字符串比较的结果。只有上表中的 `unavailable` 来自实际模型状态查询。身处页面、扩展后台或普通工作线程，所能访问的接口也应单独核对。[Chrome 的就绪状态与用户操作要求](https://developer.chrome.com/docs/ai/get-started) · [五份外部来源的原件记录](../manifests/browser-editions-20261210.json)

## 复查

在仓库根目录运行下列命令。第一个浏览器脚本需要 Playwright CLI，第二个还需要能从临时目录加载扩展的 Chromium 可执行文件。字符串形参用本机实际路径代入；两次检查结束时都会关闭其临时会话。

```text
python -B -X utf8 research/reading/cross-platform-offline-20261210.py <Playwright-CLI-JS>
python -B -X utf8 research/reading/cross-platform-message-20261210.py <Playwright-CLI-JS> <Chromium-EXE>
python -B -X utf8 research/reading/easy-vibe-browser-editions-20261210.py
```
