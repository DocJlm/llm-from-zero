# 1304 缓存分配候选交接

2026-09-21。完整候选已完成，作者检查通过；停止写入，等待root审阅/独立接收。尚未正式并站或浏览器验收，可以按候选真实状态私有备份。无Git、docs、catalog、Lab或原冻结修改。

## 交付

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `inference-cache-allocation-course-candidate.md` | 40012 | `8a75cd0141e6838e8ebc93178b62631ffa6c8b94328de68d1b5ad07c76402646` |
| `inference-cache-allocation-course-author-check.md` | 7396 | `93e57bc158725f043045dae4401fa5f149e39c55a2103a9ceb8ea085e74cf2f8` |

全部位于research/reading。此handoff不自哈希；最终字节身份发送给root，不另建冻结脚本/多代清单。

题名《请求长短不同，缓存怎样分格子》，id `course-inference-cache-allocation`、kind course、order1304；正式建议路径 `/zh-cn/course/13-inference-deployment/cache-allocation` 当前尚不存在，root负责接入。前置已核903/904的实际path/id，未填不存在的1301–1303。

## 内容与检查

11节+6题完整详解；原创三token提示/两分支显式fork/第三请求的小例，层头载荷、逻辑寻址、尾槽、COW、释放、全局softmax、重算/交换、排错及一次有界纸面操作设计。两份text伪代码给明确输入/边界，未装作可运行GPU程序。最后生成token尚未处理则无KV，处理长度与文本长度分清；发布新长度须等K/V就绪；设备在途与额外缓存持有者不被简化引用数漏掉。

实际静态渲染105公式（16显示+89行内）、6详解、7 text围栏；4唯一正文内部链接存在，2先修身份核实。作者逐项纸面核容量/共享/分母/恢复/练习；没有调用模型、exp、矩阵、模拟器或新旧Lab。正文未声称保存结果或吞吐；外部性能仅采用固定论文必要证据与条件。

实际阅读范围、来源SHA和定位失败说明均在author-check。沿用刚封版Paged/Orca全文研究，不扩大现代框架调查。Lab43仅继承已核基础，0重跑。

## root接续

可先备份这3个写作文件；完整首版公开仍由总任务验收控制。接入时补本编未来前后文导航但不倒填本次已存在；检查公式移动宽度、表格与页面交互。本次没有全站build/浏览器验收，不以静态渲染或候选写完替代它们。后续INF-A实现另行统一固定，正文的纸面例不新增执行预算。
