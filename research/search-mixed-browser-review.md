# 中英混排检索的有限浏览器验收

2026-09-21。使用已安装的 `agent-browser@0.38.1`，沿此前已读的 agent-browser / agent-browser-verify 工作流，新建专属会话 `llm0-search-mixed-qa`。只检查约定的四个查询，没有重做 1401 的公式、答案或旧章节功能。会话已关闭。

预览为 `http://127.0.0.1:4294/llm-from-zero/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.html`。首次直接 open 后立即 snapshot、errors、screenshot。真实命令、结果、首次直接 open 与采集异常见 [JSON 记录](search-mixed-browser.json)。

## 查询结果

| 实际输入 | 本次显示的结果 | 核对 |
| --- | --- | --- |
| 单个注意力 | 2 项 | 首项是《请求长短不同，缓存怎样分格子》§10，实际点击成功 |
| GPU显存 | 16 项 | 包含 1401 §4.3 E12“让输入本身足以确定证据边界” |
| 为学习助手写一份可执行的考卷 | 16 项 | 首项是完整标题，其余为本章段落 |
| 零 | 16 项 | 包含“全零和常数张量，要单独处理”等正文小节 |

这里的数量是当时界面实际列出的项目，不是全部匹配总数。只对新命中的 PagedAttention 结果执行了实际点击：进入 `cache-allocation#_10-…`，搜索浮层关闭，正文中的“PagedAttention单个注意力kernel比FasterTransformer多20–26%的延迟”可见。随后保存并实际查看该段截图，没有打开论文或执行页面命令。

## 首次加载观察

第一次输入“单个注意力”时，索引尚未加载完，界面没有结果；初始截图和空结果读数保留。索引完成后出现两项结果，未重载页面或重复发起该查询。本次索引资源为 `@localSearchIndexroot.CbouoDwQ.js`，HTTP 200，资源 duration 为 **17283.5 ms**。

以下全部来自同一条已存在的 PerformanceResourceTiming 记录，时间单位为相对当前文档时间原点的毫秒：

| 字段 | 实际值 |
| --- | ---: |
| startTime | 39970.90000000596 |
| requestStart | 39971.30000001192 |
| responseStart | 48900.20000001788 |
| responseEnd | 57254.40000000596 |
| transferSize | 2496963 B |
| encodedBodySize | 2496663 B |
| decodedBodySize | 15770916 B |

这些读数区分请求与响应阶段，不足以确定等待来自网络、服务端还是其他原因，也不是完整交互耗时或性能达标证据。本轮证明指定查询能够命中；首次加载等待仍然存在。

最终记录的 28 项浏览器资源均为 HTTP 200，启动和结束 errors 均为空，最终 console 为空，没有错误覆盖层。

## 证据与采集边界

7 张截图均已用 `view_image` 实际查看，身份保存在 JSON：

- [启动页](screenshots/search-mixed-startup.png)。
- [首次查询仍在加载](screenshots/search-mixed-attention-first.png)、[结果出现](screenshots/search-mixed-attention-results.png)、[点击后的混排正文](screenshots/search-mixed-attention-paragraph.png)。
- [GPU显存](screenshots/search-mixed-gpu.png)、[完整标题](screenshots/search-mixed-title.png)、[单字零](screenshots/search-mixed-single.png)。

标题截图调用后，采集包装器写 JSON 时发生一次 `OSError: [Errno 22] Invalid argument`，终端 chunk `c7177b`。截图文件实际存在且已打开查看，但该调用的 CLI 原始 stdout 未成功写入 JSON，不能补造为成功事件；在 `collection_failures` 中保留缺口。此前标题结果读数及后续操作均正常保存，没有为补日志重做查询。

未修改源码、依赖、课程或 Lab；未执行模型、实验、构建或 Git。结论仅覆盖这些实际检索及一次新命中跳转，不表示全站搜索召回率或性能已全面验收。
