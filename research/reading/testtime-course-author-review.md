# 1110与Lab64作者交稿记录

2026-09-20。本批状态为完整作者候选，根代理已全文审稿，KL独立审校进行中；没有并站、浏览器验收或Git操作。不是整书验收完成。

## 正文与实际核查

候选`testtime-course-1110.md`最终SHA：`3bd7283dd38d566ce38dcf1fef897a8d40d9a09639db3fbc35b9a82b85632ac3`，38373字节；10节、6道完整答案、111处公式、2个Python块、2个Mermaid块。

说明了固定权重下生成/选择/离线评价三角色、众数和答案边缘化、有限无放回覆盖与iid无偏估计的条件、ORM/PRM/rollout value的区别、评分聚合、搜索/修改、估难成本、全生命周期资源。实验表为人工固定池精确枚举；没有真实模型、训练、质量提升、GPU时间或现金价格主张。

作者阶段先有四次Markdown/严格KaTeX静态检查对应文字修订前后，结果保留`math-check-v1`至`-v4.json`。KL随后要求精确解释PRM中性标签及预固定样本数n，修改前完整候选原字节归档`testtime-course-before-final-review.md`（SHA370c0b8c9fb5df55fc2ddcc637039c4fdeaf02bac410fce7a89cb31d3da249df）。最终两处修改后，第五次静态调用因root已并站同ID页而在目录身份检查处拒绝，未进入数学渲染；保留`math-check-v5-error.json`记录。新的math-final入口只在相同URL/ID位置用候选替换已并站页，第六次通过。最终111处公式在实际Markdown转换后均产生KaTeX节点，先修ID/标题/路径、related和知识依赖DAG通过。2个Mermaid块只核文字与结构，没有本批浏览器渲染声明；网站整体由root接入验收。

两段Python在同一namespace按正文顺序执行。第一次检查器错把`summary.methods.plurality`当直接分数，遗漏其`success`层，四个已完成检查、两个代码块载入和20条子集执行均已保留，异常为`KeyError: n`。这是检查脚本的保存字段读取错误，没有改变章节函数或实验源码。原脚本与`chapter-check-v1.json`原样保留。

新`chapter-check-v2.py`仅修上述字段及新输出名，第二次通过11项正文协议检查、22条子集；另核4行宏平均表、5种路由结果和2组生命周期数值，共11项迁移记录。两个尝试合计载入代码块4次、执行有限子集42条；不是只报告最后一次成功。未导入Lab64机制、未完整构建report、未重跑23组实验套件。之后只有中文/引用修订，`chapter-binding-v2.json`确认最终两个块与已执行块SHA相同、表格仍对应原报告，因此没有第三次执行代码例。先前binding记录与脚本也保留。

根审建议已采纳：每轮展开数与筛后保留数分开；Python完整版本身份与运行兼容范围分开；396条只称等权子集主表选择，报告另有3池×4个固定前缀×4法=48条诊断选择。`maximum_candidate_frontier`搜索字段取筛前生成数最大值2/4，不冒称保留宽度1/2或程序全部历史对象的峰值。

## 本轮原文回核范围

设计前完整读取的10份本地研究笔记及范围记录见已冻结`testtime-course-reading-intake.md`。其中历史待审状态是当时记录，后续由批准及本交接推进，不改写旧记录。

本次写作额外完整读取18份缓存TXT：Self-Consistency v4物理p3；Training Verifiers v2 p3、5；Let's Verify Step by Step v1 p3、6、9、10、19、20；Test-Time Scaling v1 p5、6、7、11、12、14、15、26、27。身份见`testtime-course-chapter-source-scope.json`。先前误定位的p9/10也真实读过，随后将Lightman聚合出处纠正到附录F.2 p20，将Cobbe最终标签出处指到p5；没有把这些页据为一次新全文阅读。

本轮只回读TXT，没有重新打开PNG/全部论文。此前原研究包已经逐页检查图表，本次复用该记录；这里不把对文本图注的阅读冒称重新视觉核图。Self-Consistency与Cobbe此前全文由root完成，不冒认为作者本人全文重读。Training Verifiers p6另做过rg定位，只一条命中，不算整页已读。

采用证据包括：Lightman E同结果标签铺到各token、F.2的乘积/最小聚合；Snell 2,048估难样本成本排除、test bins两折、soft rollout value、修改训练及38%逆转、图9 oracle条件与生命周期式。没有把作者统计近似推广到任意模型或使用期。

## 冻结数值包后的唯一文档更正

root根据KL审阅授权，将README中“也不读取/执行报告目录里的Python源码”改为“也不导入/执行报告目录里的Python源码（会读取其字节以核对身份）”。修改前准确字节归档到`labs/64-test-time-selection/archived-docs/formal-v1-README.md`。除此一处短语，原字节不变。

旧数值freeze及全部输出原样保留；本交接脚本显式把旧清单的README映射到该归档，其余133项按原路径核验。当前README和归档新路径纳入本次写作freeze。旧`testtime-course-numerical-freeze.py --verify`针对原快照，不再适用于已修文档的工作树；使用新总核验入口，不能让它失败后重写旧清单。没有为此文案更正重跑数值。

数值执行和Windows一次环境失败、一次预设失败的真实边界仍见原`testtime-course-numerical-handoff.md`，本批未修改这些产物。最终包只保证作者交付范围；独立审校与并站由root继续。
