# 看不见的上一轮还在请求里吗

从[第 1512 课的互动练习](../../docs/zh-cn/course/15-applications/task-state-and-memory.md#screen-and-messages)回查材料。研究起点见[三幅图的可见范围](../reading/visible-and-sent-20261228.md)。实验使用本书的 Lab94，不请求模型，不评测回答质量。

## 复算六份输入

[程序](message-visibility-20261228.py)核对读者 ZIP 及其中 Lab94 的 71 个文件，再在临时目录导入包内的控制器、运行时与准备程序。作者工作树没有展开 ZIP 时直接从 HEAD 读回字节。三种写法各从 N01 的初始条件单独建两份临时数据库，任务 TS01、持有者 owner-A、准备状态和可见资料相同。这里只运行到组装消息，不推进提议、保存或恢复。每次组装都会经过控制器的现行范围检查。

在每种写法内，只改一件事，把当前输入副本里 M01 的撤回标志从假改成真。另用一项改动检查资料访问范围，把 T01 限制为仅教师可读，此时当前任务绑定不再匹配。三次都以 `revalidation_required` 停在写新消息之前，消息文件数保持 2。旧消息仍然存在，不能将拒绝组装等同于删除旧文件。

| 写法 | 条数 | 有 M01 时的字节数 | 撤回后 | 减少 |
| --- | ---: | ---: | ---: | ---: |
| 两条原话 | 5 | 5,550 | 5,113 | 437 |
| 错误摘要 | 4 | 5,422 | 4,985 | 437 |
| 结构记录 | 4 | 6,905 | 6,468 | 437 |

[实验记录](message-visibility-20261228.json)按共同开头、三种中间段、两种结尾保存消息。保留每份完整数组的 SHA-256 与字节数。检查内容包括当前资料 E01、E02、E04 的顺序，另一持有者的排除原因不进入模型消息，已接受回执为空，模型请求数为零。第 3 条的结构记录中再次附上资料，因此 4 条可以比 5 条长。结果只对应本次作者准备的输入和消息的紧凑 JSON，未套用聊天模板或计算 token。

## 页面验证

[两个完整课文的临时构建](message-visibility-20261228-site.py)使用书内 Markdown 设置、字形样式和流程图组件。[交互验证](message-visibility-20261228-site.js)在宽 320 像素的触屏和宽 1280 像素的键盘环境操作，分别用 17 像素浅色与 22 像素深色的正文字号。六份数组各对照显示与折起两种状态，共 48 项。浏览器在每项中从组件取完整原文，重新编码和计算摘要，检查显示值、笔记、回执和横向溢出。另打开[第 1310 课](../../docs/zh-cn/course/13-inference-deployment/model-service.md)的两台电脑对照，核窄屏表格。复查过四张截图，只留[输入和结果摘要](message-visibility-20261228-site.json)。

第一次临时构建没有注册课文已有的异步 MermaidDiagram，浏览器报告服务端渲染与客户端节点不匹配。对照正式主题补入注册，要求结构图实际显示，重跑通过。早先截图遇到导航条遮住组件边缘，最终只在截图时调高视口并把练习居中。交互检查时视口高度为 1,000 像素。临时目录已移除。此处只核两课，不替代整站与独立读者版检查。

在项目根目录用 Python 3.13.7、jsonschema 4.26.0 复算，最后一条的参数为本地 Playwright CLI 入口脚本。首次登记用 `--write` 生成输入记录、`--record` 保存站点结果，复核不需要覆盖原记录。

```powershell
python -I -B -X utf8 research/first-edition-review/message-visibility-20261228.py
node --test tests/message-visibility.test.mjs tests/final-blank-lines.test.mjs
python -B -X utf8 research/first-edition-review/message-visibility-20261228-site.py $cli
```

[练习测试](../../tests/message-visibility.test.mjs)和代码围栏测试共 6 项通过。固定 README 是早期设计时的输入之一，保留原字节。读者启动实验应按 START.txt 和 Lab94 的 IMPLEMENTATION.md。
