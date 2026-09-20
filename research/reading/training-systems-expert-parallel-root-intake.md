# 1214 专家派发研究接收

2026-09-21。root 已完整读取 notes、reading、design.md、design.json、handoff；解析freeze并核7产物、13上游/提取缓存、6继承依赖共26身份，字节/SHA全部相符。研究包已在 `2b873715197feb4a429f01d7cfad5096090479f9` 私有备份；缓存仍在忽略的.references，不提交。

notes SHA `5fef79cb9b66779a29c666a94fc3d013df5cc5f911b7d4bcea02a6022aeb1048`；design.md `edae936781b8561cab3a5fe3066f00da9080f609ed2a484a6c24d70f6609ca81`，design.json `13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1`。本次读笔记与身份检查不新增原始论文/官方页面全文阅读；具体原件范围依reading中的研究者台账，原有Switch/DeepSeek全文也不重复计数。

教材采用从固定路由开始的dispatch/compute/combine，需保留token/expert/owner/weight/缓冲位置身份；top-k扩路径不扩原token/目标数。两次排列与最后多对一SUM不同。门权已在专家内加入时不能又在unpermute重复乘；一般非线性专家不能把w任意搬到输入前。空专家/空owner、容量丢弃/容量padding/FP8对齐padding分开。

固定Core0.15.0代码和官网snapshot分别留身份。容量ceil和local范围、group-limited代码分支、position tie、页面新字段/旧图flag及注释与函数体差异只用于收窄本书表述，不扩成无关框架审计。EP与dense双generator的8rank表描述同一world，不把所有缩写相乘；expert-DP梯度同步也不是跨EP累加不同专家。

唯一fixture：4token/4expert/2owner/top2，8路径，W[out,in]16参数，目标sum(G*Y)无均值分母。原始派发记录与独立字面P、参照全16行/候选8行计算、dX多路SUM及dW带权累加具有明确教学目的；expert3为空而owner1不空。按Y8/L1/dX8/dW16共33值比较，计划2F2B/1autograd/0更新。360B只为已声明的四向向量与一次门权远端发送账，非完整训练通信或实测。

root静态审读未发现阻断，独立设计审查正在进行。后续实现路径拟定 `labs/76-expert-dispatch/`，尚未创建或执行。设计接收不等同源码/数值验收；不预填Y/L/梯度、不新增drop/pad/空owner试验，待独立审查后再安排实现。1214 handoff中Lab74“未执行”只保留该研究作者未执行Lab的范围；根任务实际Lab74已另有唯一运行与独立结果记录，不据旧交接反写执行历史。
# 独立设计审查接收补记

2026-09-21，root 全文读取 `training-systems-expert-parallel-design-independent-review.md`（16490 B，SHA256 `ab534966fc08d5a248b12edef1b4dbd7c978806fa5f0863c426803a32e21ce7f`）。无阻断问题，原设计字节不变；报告已随 `c71eede` 推送。

接收范围包括 W[out,in]、16参数/33对、独立P、split转置、两层普通置换与最后多对一SUM、门权在每个方向恰按合同一次、320+40 B远端发送。空专家3不覆盖空owner或零EP split。没有运行派发或计算Y/L/梯度。已分配独立正文候选与Lab76静态实现，数值执行仍待源码审查和备份后进行。
