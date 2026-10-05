# Lab90实现前输入冻结

本目录的完整JSON与锁定依赖先提交，再实现程序。主路线同一允许集合上的Lab88词法+Lab89已存完整向量分数，RRF后真正执行固定CPU交叉编码重排。没有用支持标签预设模型排名。

requests.json包含26个继承来源请求、8个浅/深对照和1个c0对照。Q09/Q10/Q11保留为明确拒绝，visitor为空集合；S0–S2为明确历史快照，S3当前。全部字段已展开，不在运行后挑选案例。

config.json固定6模型文件、32依赖、CPU FP32 eager/2threads/batch4/seed0；64 query token/512总长/only_second，空白拒绝，C0除TAB/LF/CR以及DEL拒绝，字面特殊符号原样保留并记录。query/段落都走批量pair入口。位置ID按原模型规则，不人为修改mask。raw logit排序，Fraction RRF精确和，同分doc_id。

异常矩阵完整原文包含请求身份/预算/空/长/控制字符、pair、输出shape/非有限、重复路、JSON和文件绑定；只能检查确定性合同，不要求模型正确排第一。test解释expectations/支持标签；正式评分不读取它们。training-design只是明确五步设计。

上游快照/权重不上Git，upstream-bindings和结果输入副本保留可核查SHA。旧Lab不修改、不advance、不重跑编码器。资源计时要说明向量是回读缓存；不能当在线双模型端到端服务性能。
