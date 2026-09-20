# 1209完整候选：作者范围与静态检查

2026-09-20。候选已完成10节和6份详解，等待独立审读及root接入；本记录不是网站或通信实验验收。仅写本轮candidate、author-check、handoff三份Markdown，未改正式docs、labs、原研究、上游缓存或Git。

## 被检查版本

- 路径：`research/reading/training-systems-collectives-course-candidate.md`
- 题名：多个进程怎样交换结果
- id：`course-distributed-collectives`
- order：1209；part：`第十二编 · 训练系统与资源核算`
- root已认可的正式目标：`/zh-cn/course/12-training-systems/distributed-collectives`
- UTF-8字节：43,844；733行
- SHA256：`7b3fd23404ef765ad61243f4c2cb6e86f4abca22f1a3e9c1a2b05f42e1a70bf9`

正文没有code/Lab编号、实验结果路径或虚构命令。后续1210/1211/专家并行只按文字承接，未制造尚不存在的页面内链。

## 本轮真实阅读范围

以下五份已封研究产物本轮重新全文读完：collectives notes、design.md、design.json、reading、root-intake。没有通过作者笔记阅读冒称本轮又读完全部原始NCCL网页、十张图或PyTorch/NCCL源码；采用原始来源版本和范围继承这些封版记录。未新开原文审计，也未扩DDP、FSDP/TP/PP/EP实现。

`curriculum-training-systems.md`读取1209完整段119–127及检索显示的知识依赖、1210/1211/1214、TS-E/TS-F与来源规划相关片段；不是本轮又全文读全编规划。为格式与导航读取activation-recompute前100行、compute-and-bandwidth末80行，检索现行第十二编id/title。曾先尝试不存在的training-recomputation文件，未取得内容，后正确定位activation-recompute。Windows的通配rg路径和一次PowerShell哈希管道有语法失败，随后使用正确命令；它们没有启动任何实验。

候选写完后按1–245、246–455、456–末尾完整回读。静态检查脚本仅解析全站frontmatter的id以核两项related，不代表人工通读全站正文。没有浏览器/桌面/手机视觉验收。

| 继承文件 | 字节 | 本轮交接时SHA256 |
| --- | ---: | --- |
| `training-systems-collectives-notes.md` | 21184 | `18b0000939d0225eb074b8576c138b9f0536d8f0700e79afac19d4d438c75734` |
| `training-systems-collectives-design.md` | 13489 | `1509fc99f2ef93e4dd7e35bd04b027f090b2480f92c6eb7619087a2341b4ba52` |
| `training-systems-collectives-design.json` | 2537 | `d09a62033afbe13fdc796227e3634f93f718301d04ba857ebae846af233ac837` |
| `training-systems-collectives-reading.md` | 10581 | `b5ed0d6055b34fdbb448b0f35b253978455b12805c9397bfdd69f8ddd9f9ce02` |
| `training-systems-collectives-root-intake.md` | 1844 | `ddf4b9ebfbdd603c507f2a77807a94bc475d3c477ec7444629ecd9a152b440ad` |
| `../curriculum-training-systems.md`，仅前述段落 | 38138 | `877f691d27317e9ef6e63d93ba045ff8cee89891127115860a8f582b4d11062b` |

前五项相对`research/reading/`。规划文件是持续更新的公共规划；这里的身份只标识本轮交接时点，不要求后续制作冻结全编规划。

## 技术采用与纸面自查

| 候选位置 | 自查内容及结论 |
| --- | --- |
| §1，68行起 | global/group/local rank与device分别定义；PyTorch2.8 src/dst是global，group_src/group_dst是组内；子组默认创建全world参与、顺序一致；不把NCCL root直接当设备号。 |
| §2，95行起 | 六原语共享同一四rank输入；broadcast所有成员参加；reduce仅根有最终结果保证；all-reduce长4，原数组all-gather长16；reduce-scatter后的小段收集长4；all-to-all无求和且按来源排序。 |
| §3，226行起 | 参与、顺序、dtype/shape及元素语义不同；列表all-gather不等长能力不跨后端泛化；Gloo采用SUM路径，数学分片不当作理想ring实际流量。源码的非默认op静态疑点留原研究，不写成已复现故障。 |
| §4，259行起 | 参数/计数条件明确；全局有效目标梯度2，错误rank均值1，错误非空rank均值4/3；空rank的0是求和恒等元，不是有效样本或可缺席理由；DDP本地缩放推导留下一章。 |
| §5，304行起 | `R[s,r]=S[r,s]`；行数不是字节；rank2接收[2,0,0,1]与三个标识；8行含2本地/6远程、5非空远程包、int64远程48字节；只描述派发，未宣称专家训练或自动回填。 |
| §6，358行起 | 轮初快照；归约rank0分别接片2值7、片1值4、片0值14，结合自身后10/6/15；三轮后片0完整。收集只复制完整片，rank0依次收48/37/26。6轮24消息、每rank发送/接收各48、全组发送192；只计应用载荷。 |
| §7，425行起 | 理想单环等分、启动与单向带宽假设齐全；时间为近似模型而非实测或无条件下界。algbw/busbw尺寸与系数分开，all-gather/reduce-scatter按完整数组尺寸；小消息1微秒显著标假设。历史双树图不同负载不混合。 |
| §8，479行起 | CPU成功wait后使用；GPU普通NCCL wait建立调用时当前流依赖，不普遍等CPU设备完成；保留blocking/timeout/barrier例外；保活不是允许原地改，detach共享storage，完成查询不能代替错误处理。 |
| §9，513行起 | 全部实验仍是设计：模拟61消息/7快照/16检查，真实Gloo2rank每人6操作共12应用发起，GPU另有条件。模拟不证明流/通信/性能，真实调用不等网络包数；无新增计时或故障扫描。 |

六题逐题纸面核算与逻辑核对，未用脚本求和/模拟通信：

1. 571行起：根、all、原数组/归约片段对应输出；16与4元素来自不同输入。
2. 588行起：全局3/组内1/本机1；子组与world和巧合相同，平均分别[7.5,13,18.5,24]与[3.75,6.5,9.25,12]。
3. 614行起：目标权重为1/4、2/4、1/4，得到2；与1及4/3区别明确。
4. 646行起：行宽改3个FP32后，每行12字节，远程72、本地24；split仍填2行而不是24字节。
5. 665行起：P8/M64MiB、假设4ms，单向112MiB/接收112MiB/全组发送896MiB；algbw15.625GiB/s、busbw27.34375GiB/s，双向合计换算54.6875GiB/s不与单向指标混比。
6. 706行起：CPU别名提前改错；GPU消费流缺依赖；入队计时不等设备时；没有把所有wait都称阻塞或非阻塞。

## 实际执行过的静态检查

一次完整文档检查使用项目已有gray-matter、Markdown-it、KaTeX，读取候选但不写正式文件：

- YAML/frontmatter解析、Markdown AST解析通过（1333个AST token）。
- 108处数学输入全部KaTeX语法通过：27显示、81行内；只做语法渲染，不计算公式数值。
- 6个details开闭及6个“展开详解”summary匹配。
- 3条前置的id/title/link逐项匹配现行正式页；2条related存在；3条正文内链目标存在。
- id/order/part与root已认可目标一致，无code字段、Lab71或results路径，无异常控制字符。

自查时修正一处前置显示题名：1204现行正式题名是“一次更新慢在哪里，怎样把时间量清楚”，已经在静态检查前改正。未因本文去修改上游固定来源、设计或任何现有结果。

## 未执行与交接边界

本轮模型/自动求导/标准库数值模拟/真实通信/worker/GPU/benchmark/故障注入均0；没有Torch/NCCL/MPI导入，没有建立Lab71。没有VitePress构建、站点目录写入或浏览器验收。新候选不是既有研究中16项模拟检查或真实12个collective已通过的报告。

可以进入独立正文审读及正式接入；需要root后续完成的仍是技术独立审阅、正式页排版/导航与网站验收。如果未来制作通信实验，再按已封设计落实源码、预算和首次真实结果，不能把本章纸面预期改称现成日志。
