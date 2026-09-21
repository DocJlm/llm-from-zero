# 新预览与搜索：一次桌面定点验收

状态：完成，未发现本次范围内的页面或搜索阻断。2026-09-21，独立会话 `llm0-search-preview`，agent-browser 0.38.1，1440 × 1000。服务由 root 启动，地址为 `http://127.0.0.1:4295/llm-from-zero/`；本次未启动或修改服务，未重建网站。检查结束后已关闭独立浏览器。

## 实际操作与观察

| 项目 | 实际观察 |
| --- | --- |
| 新会话首次打开规范首页 | 首页完整显示，导航、搜索、主标题和入口可见；立即取得 snapshot、errors 和截图。 |
| 直接打开 1401 clean URL | 《为学习助手写一份可执行的考卷》正文首屏、侧栏、页内目录和公式显示；没有错误遮罩，errors 无输出。此处为首屏与导航检查，不是整章再审。 |
| 首次打开搜索，输入“单个注意力” | 两条结果：缓存分块章第 10 节、性能分析章第 8 节。实际点击第一条，模态框关闭，URL 含该段锚点，匹配标题距离视口上沿约 123.7 px；截图实际显示该段及包含“单个注意力”的正文。 |
| “GPU显存” | 模态框保留 16 条可见结果；首项为本地部署章 NVIDIA GPU 与 CUDA，结果中也有 1401 的 E12。这是本次显示数量，不声称完整召回率。 |
| 1401 完整标题 | 16 条可见结果，首项为对应章节主标题，后续为该章段落。 |
| 单字“零” | 16 条可见结果，包括“全零和常数张量，要单独处理”等。查询后记录中索引请求总数仍为 1。 |
| 规范目录 `/zh-cn/course/` | HTTP 200，实际显示系统课程目录。 |
| 无尾斜线目录 `/zh-cn/course` | 浏览器最终到规范目录，Navigation Timing 的 redirectCount 为 1、最终状态 200；另一次只读 HEAD 明确返回 302 和 Location `/llm-from-zero/zh-cn/course/`。 |
| 不存在的 `/qa-missing-search-preview` | 浏览器导航状态 404，页面显示站点 404、导航及返回首页按钮；不是用 200 首页伪装。 |
| 关闭 | CLI 明确返回 Browser closed，exit 0。 |

本次 errors 检查点没有返回页面异常；不存在页的 HTTP 404 是预期结果。现有 404 页面仍使用英文标题和引文，本轮仅验证页面及状态码，没有修改文案。

## 首次索引请求的真实时序

索引名：`assets/chunks/@localSearchIndexroot.CbouoDwQ.js`。在首次真正点击搜索按钮前，本页面 Resource Timing 中没有该索引。点击成功后发起一次请求，响应状态 200、HTTP/1.1、`contentEncoding=gzip`。

以下值来自浏览器 Resource Timing，单位为毫秒，时间原点是该次 1401 文档导航；不是 CLI 墙钟：

| 字段 | 保存值 |
| --- | ---: |
| startTime / fetchStart | 63938 |
| requestStart | 63938.30000001192 |
| responseStart | 63940.40000000596 |
| responseEnd | 64353.90000000596 |
| duration | 415.90000000596046 |
| encodedBodySize | 3,860,397 B |
| decodedBodySize | 15,770,916 B |
| transferSize | 3,860,697 B |

因此本次资源条目的持续时间约 415.9 ms；从 requestStart 到 responseStart 约 2.1 ms，从 requestStart 到 responseEnd 约 415.6 ms。该请求没有返回 Brotli 编码。磁盘索引与本次 decoded 大小相符，原始索引没有因换预览器而缩小。

“冷”只指新独立浏览器会话尚未请求此索引；没有清空服务器或操作系统文件缓存，也没有测试公网、慢网或其他机器。单次下载不能推出所有请求的延迟分布，更不能把 415.9 ms 称为从点击到搜索结果绘制的全部时间。

另保存了首次查询 input 与结果 DOM 出现时点（99492.90000000596 / 99706.59999999404）。输入查询前索引已加载；中间含人为工具操作间隔。这个约 213.7 ms 的 DOM 观察也不是冷搜索总延迟或浏览器 paint 时间。本轮不据此声称页面达到某个普遍性能指标。

## 原样保留的工具失败

首次使用未加引号的 `@e51` 时，PowerShell 把它解释为变量并报错；该 shell 返回 exit 0，但浏览器点击并没有发生。随后一次局部 snapshot 找不到尚未打开的模态框；使用已失效引用点击又返回 Unknown ref，再次 snapshot 仍未找到模态框。

改用已观察到的按钮角色和名称定位后，点击成功，再依据新 snapshot 操作输入框。以上四条失败及后续成功 stdout 都保存在 JSON。它们不是网页抛错，也没有重复触发索引请求。1401 和目录的大 snapshot 输出由工具截断，保存时保留截断标记，没有声称完整 DOM 已存入记录。最初首页 snapshot 已在工具中实际查看；本 JSON 只补录其观察摘要、空 errors 输出及截图回执，其后命令保留工具返回文本。

## 截图与身份

九张截图均已经实际使用 view_image 查看：

- `search-preview-home.png`：首页。
- `search-preview-1401.png`：1401 首屏。
- `search-preview-query-attention.png`：混排查询两项结果。
- `search-preview-attention-target.png`：实际点击后的第 10 节。
- `search-preview-query-gpu.png`：GPU显存结果。
- `search-preview-query-title.png`：完整标题结果。
- `search-preview-query-single.png`：单字结果。
- `search-preview-directory.png`：规范目录。
- `search-preview-404.png`：真实 404 页面。

它们都位于 `research/screenshots/`；逐文件字节数与 SHA-256 已写入 JSON，未另复制旧截图。

本轮身份：

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| preview.config.mjs | 1880 | 280e48971ed214467e18b7005e3212c2e8774c71adc01dd9262310771871ad84 |
| package.json | 904 | e122477297eb0a73a61de46393156f1dc0a6fe029054675c7d408b646c4ed3e5 |
| package-lock.json | 132257 | 131c3c5253f64f5b483702288ba67d7c0fdc43d87b97f913bfd980a9f4d36da2 |
| @localSearchIndexroot.CbouoDwQ.js | 15770916 | 845ada87580de3b1daba610990a597dd887a866613e54b2fb82e0fb3fe21c6ce |
| research/search-preview-browser.json | 152397 | a8b26d485e851f206a94b8624c5fba822f22a6efcf72311609aff1510676b2d7 |

JSON 已按保存字节读取、解析并核验，browserClosed 为 true。它包括实际命令返回、10 份解析后的浏览器观察、资源时序、查询链接、导航状态、失败与截图身份；不把取到 JSON 等同于重跑浏览器。

## 范围

实际读取两个 agent-browser 技能说明、完整 preview.config.mjs，查看上述网页范围、浏览器 DOM 与时序，并只读核对配置、清单、索引及截图字节身份。没有修改配置、正文或搜索实现；没有运行模型、实验、性能扫描、整站或手机矩阵。1402 新整合内容尚未进入本轮 CbouoDwQ 构建，后续 build 不自动继承本轮新增页面的验收。所有浏览器访问结束后已通知 root 可以开始下一次 build。

