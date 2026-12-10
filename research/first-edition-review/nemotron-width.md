# 从第九编走到 Nemotron 的五个发布版本

从[稀疏专家](../../docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md)能进入[四维路由例子](../../docs/zh-cn/models/nemotron-latent-width.md#who-routes)，从[早期 Nemotron-H](../../docs/zh-cn/models/nemotron-h.md)能直接到版本表。读者分别改变第三、第四个坐标，可以看到路由选择和共享支路如何影响同一份专家输入。正文还把 1,048,576 个位置的主干注意力键值算到 6、8、12 GiB，并对照 3.5 两个学生的教师和长上下文训练阶段。[版本、图页、分片头与实算范围](../reading/nemotron-releases-20261211.md)

普通生产构建共 538 个目录页，含 531 篇文章、99 个模型专题；从课程出发，经正文、先修和相关阅读可到全部文章。99 个专题正文的 412 处来源链接对回 398 个不同地址，其中沿用 394 个已核响应，本轮补取 4 个。142 张带读卡及文章中的原文地址均已重新对回当前渲染。618 项测试通过。普通站实际经 HTTP 读取 162 个 ZIP，共 722 处包内相对引用可定位。[构建与测试](nemotron-width-build.json) · [测试计数](nemotron-width-test.json) · [来源范围](nemotron-width-sources.json) · [新响应](nemotron-width-new-sources.json) · [阅读路径](nemotron-width-routes.json) · [下载核对](../reader-archive-audit-v1/production-downloads.json)

普通站 320、390、1280 像素三个视口各检查 16、19、22 像素字号。两个手机宽度的版本表可用键盘向右分别滚动 129、59 像素查看最后一列。三次从书架回到原先的键值缓存段落，段首相对于视口上沿的位置相同。390 像素视口实下载 4,989 B 的四成员 ZIP，用干净的 Python 标准库环境复算三行后又对照 256 个输入。四个新问题在普通站均排第一。[普通站浏览器回执](nemotron-width-ordinary-browser.json) · [全文检索](nemotron-width-index.json)

本地 Pages 分包重复同样的阅读与下载，在三档宽度均回到原段落。首次普通站检查在页面切换期间过早读取表格，修订检查器等候目标表格出现后，两版均从入口完整重做。两个构建中的读者包和四行程序输出相同。两版核到 12,440 条本地正文链接、9,622 个带片段链接、20,293 处公式；558 条查询的前 16 个结果逐位一致。180 节课程各向前、向后走完 179 次，覆盖 16 个跨编边界。分包中 133 个 ZIP 留在站内，29 个列为附件，网页目录共 754,625,225 B。两次构建均保留大分块提示，分包未上传。[分包操作](nemotron-width-staged-browser.json) · [检索对照](nemotron-width-pages.json) · [逐课翻页](nemotron-width-pagers.json) · [分包总记录](nemotron-width-staged.json)
