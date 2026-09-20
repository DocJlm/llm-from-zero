# 1206候选作者核查

2026-09-20。候选已完成，供root独立审查与接入，不表示网站或整编已验收。只写本轮授权的candidate/check/handoff三份Markdown；Lab68源码、结果和旧研究均只读。

最终候选：`research/reading/training-systems-recompute-course-candidate.md`，39787字节，SHA256 `56e8408be79e3094b473dc7ca5a6c2e06cf92c983848ecc63f7873039ae26a73`。

## 实际读取与证据范围

完整阅读以下四份已冻结笔记/读取台账。这是本轮读取协作研究，不是自己重新通读两篇原论文24页，也不冒称全面阅读PyTorch源码：

| `research/reading/`下文件 | SHA256 |
| --- | --- |
| `training-systems-precision-recompute-notes.md` | `1a641d73fc194b98a492eaff05a939240ec64925d5d57f1542ecc8c7033381b6` |
| `training-systems-precision-recompute-reading.md` | `c5a2cc6660475f507b5c1a566ff8f3cf8b280c4ac7cd2f3598d99f9e06a93f54` |
| `training-systems-amp-checkpoint-notes.md` | `361838c42e207cea9fd72e07e275d72b9bb11b62c02d63cdbae6d42156f194bd` |
| `training-systems-amp-checkpoint-reading.md` | `67eb098b2bfed7f56c64682eac48792c4b5c962164139e67e32b7ed60538ee70` |

直接原始实现阅读范围继承紧前的Lab68设计/实现工作，确切checkpoint.py和graph.py行段见封版 `training-systems-recompute-design.md` 第2节。本轮未扩展上游阅读、未新下载。论文引用固定为1604.06174v2和1710.03740v3，现代接口固定PyTorch2.8 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`。

全文阅读本编当前前五章；第一次较长读取中1204、1205部分输出被截断，随后按行补读1204第261—415行和1205第291—355行，补齐缺口。最初四研究文件批量输出也截断，随后单独完整补读precision-recompute-reading与amp-checkpoint-notes，没有把截断内容算作完整阅读。前五章终检时身份：

| 正式文件名 | SHA256 |
| --- | --- |
| `training-step-execution.md` | `63ea11cb22ba0b95c001353735a4e8b646e90e514f6bad0ee8d37a2b04b40089` |
| `training-memory-lifecycle.md` | `08d2b338e55af1c7ef59b2a6bcbdb79cfcfba7b5723ca5e4d28db54de762568b` |
| `compute-and-bandwidth.md` | `8646d1d767e6de16bcb8d36507455523e74f87bba29c9ff920740ca377a8f42c` |
| `training-profiling.md` | `cbf3adaf3aecf101f1c027bee133da91c9dcbac4abb8f9408f5aa1ee5829882e` |
| `training-precision.md` | `dd742d369fe0a998b1b6b444d35a50e9252e75c5449b571ba8bd7719ffd15c38` |

Lab68封版设计和全部实现/README在紧前任务已全文阅读，范围与身份见implementation-check。本轮仅采用其已审具体接口、保存字段和固定预算；不再次运行。根告知首次运行完成后，以标准库JSON读取report的状态、计数、8类检查详细值、两路region日志、F统计和有命名别名的存储组。没有解码PT文件、获取loss数值或运行保存验证器。

实际结果来源：`labs/68-activation-recompute/results/reference-v1/report.json`，196263字节，SHA256 `699d1f7aa538d2f2b2b89a9fedf85614913110af24638f85f96abf22912c4418`。所列CPU运行由root完成，本作者只有只读采用行为。一次报告读取后拼接的rg使用了Windows不支持的通配文件路径，命令最终退出1；前面的JSON读取成功，随后用`rg --files`定位并核对恢复章节，未重新执行实验。

## 纸面算例与六题

仅用标准库Fraction核对文章的已有纸面算术，没有新增模型实验或随机输入。全文符号、条件和答案另作静态阅读。

| 内容 | 核对结果 |
| --- | --- |
| 正文链式法则 | x=3/2、w=2、目标5：u=3、h=9、L=8，dw=36，dx=48 |
| 16层分段 | k=1/2/4/8/16，k+16/k为17/10/8/10/17；只是省略常数的费用模型 |
| 等层最佳点 | q'=1−n/k²，q''=2n/k³>0；k=√n，费用2√n；总状态不因此次线性 |
| 不等费用 | ak+bn/k，连续极小点√(bn/a)；合法区间、整数/最长段条件已说明 |
| 练习1 | u=2、h=4、L=9/2、dw=24、dx=12；detach断路与正确重建区分 |
| 练习2 | 40/32/40MiB；普通128MiB，中间项比为4；总384→288，下降1/4 |
| 练习3 | k=3费用24；k=6费用30；导数4−36/k²、二阶72/k³ |
| 练习4 | 工作比400/300=4/3；额外60时360/300=6/5；没有当墙钟比 |
| 练习5 | 3可达槽、96字节逻辑载荷、64字节storage；dead/空地址/权重别名限度明确 |
| 练习6 | 起点、默认元数据、early_stop、RNG覆盖及step部分更新语义逐项回核固定接口与实现合同 |

递归对数保存与O(n log n)前向工作分开讲，没有将它拼接为只额外一次前向。权重更新限制收窄为“不能提前改变后续求导/重建仍会读到的权重”，本实验统一在全部backward结束后step；未无条件否定其他经单独论证的optimizer-in-backward方案。

## 实测采用核对

- report为complete/true，8类检查均true；实际原前向/loss/backward/optimizer各attempted=completed=2，目标呈现16，region进入3、Block进入6。
- 输出/loss比较2个Tensor、参数梯度29个、更新后的参数/optimizer/buffer比较组118个，均精确相等且最大绝对差0。正文称逐Tensor精确相等，没有将`torch.equal`无限推广为不同实现必然相等。
- 普通F：历史和可达63槽、34568逻辑字节、33096去重容量；checkpoint：历史和可达15槽、3304逻辑字节、2856去重容量。差30240字节只属于该外层同点集合，非完整峰值或实际释放量。
- checkpoint的`empty_storage_slots=[2]`是零基槽号2，只有一个空槽，不误读成“两份空槽”。两路dead列表在F均空。
- 原前向两路均完整进入/返回两Block；checkpoint反向region进入、Block0进入/返回、Block1进入，无Block1/region正常返回。本文没有据6个Block入口算完整6次Block FLOPs或时间。
- 采用若干命名别名解释外层减少：模型仍持有Block权重；checkpoint外层仍有边界、final norm、head、目标等。未公开storage实际地址，未跨路径比较地址身份。

## 文字、公式和入口检查

三条先修的id/title/link已逐项与正式页核对：1201执行流程、1202内存生命周期、1205精度。相关项1204，正文内部5条去重页面路径均存在；修正初稿把磁盘恢复放在第七编的误链，实际为第四编 `checkpoints-and-resume`。候选id为`course-activation-recompute`，order1206，建议正式URL见handoff。

正文有6题及6个展开详解、2个Python块、1个bash块。两Python块均AST解析通过但未执行：第一块是已存在model/ids的计算摘录，不是独立脚本；第二块只读已有JSON。最终将JSON示例缩为显示槽数和容量，避免一次打印整个观察结构。

所有公式使用本网站的`$$`显示块或`$`行内格式，没有`\[...\]`。使用现有KaTeX0.18.1对9块显示公式和116条行内公式共125项调用`renderToString`，设置`throwOnError: true`，均通过。最后改动仅缩短Python打印字段，公式未改变；两个代码块再次AST通过。没有整站构建、浏览器或手机验收，因此这些静态结果不代替真实页面渲染。

## 未验事项

root安排的独立Lab68结果审校与章节审校、正式接入后的元数据/内链全站检查、公式数量与HTML渲染对应、移动端宽度仍由root完成。作者没有重跑Torch、模型、训练、Timer或Profiler，没有GPU测量、长期质量结论或新的Dropout实验。
