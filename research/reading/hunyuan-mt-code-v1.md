# 混元翻译评分、训练入口与原创合同

2026-10-25，父d1ac704e62e1a6704199592e7e9bfc5b815d2774；上轮为progress。本批继续实际源码采用，Goal active，正式361正文+7导航不变。

## 来源与阅读范围

Hy-MT2固定ff1903ec；33新仓库文件及22HF/Transformers文件共55缓存。完整文字阅读40文件、部分11、数据仅结构扫描1、身份元数据3；每文件范围与观察见manifest的reading_scopes。新论文全文/Datawhale信用均0。

- [评分笔记](../hunyuan-mt-code-v1/notes/evaluation.md)：实际读5评分/入口/config代码及init、依赖；复合键/fallback、skip变量绑定、缺失分母、None合成、规则局限、裁判解析。
- [训练笔记](../hunyuan-mt-code-v1/notes/training.md)：原生dense/MoE SFT、四shell、三ZeRO配置、两LF模板/两入口/补丁、四yaml和数据注册。未执行上游Trainer/DeepSpeed/LF、安装或SSH。
- [数据与HF笔记](../hunyuan-mt-code-v1/notes/data-hf.md)：7344结构扫描对应1081个md5，复合键唯一；仅单约束1/2/11行和训练第1行人工实读，样例输出5行全文。三HF config/特殊token映射/模板、两generation配置全文；三卡片1–90行部分；tokenizer配置选键、库代码采用函数部分。数据许可只读1–45行。

## 核查结果

1. 固定上游评分30组通过。9次显式模拟裁判、0真实API。`--skip-llm`仍到达裁判函数；缺失输出会退出overall均值分母；多约束全None可合成为1。只证明当前代码路径，不能据此指控历史论文分数受影响。
2. 模板/目标mask与loss26组通过。真实Jinja+特殊ID、普通字符token替身；非完整BPE。两次纯logits loss、一次tensor backward，0模型前向/优化。全-100在默认mean损失下非有限；Dense与MoE助手起点边界不同。Transformers5.6默认return_dict=True，不能用本地4.57.3误判示例。
3. [原创合同](../hunyuan-mt-code-v1/protocol_contract.py)25组通过。严格复合键、固定分母、未知评分上下界、范围/重复键拒绝、JSON不可变值和逐字段变量多重集。仍未实现语义AST/翻译模型，不等于完整实验。

81组均有源码/夹具/日志/结果，详细运行范围见acceptance。没有模型权重、GPU、付费服务、额外代理或新试听。

## 写作与续作

新版本[家族](../hunyuan-mt-code-v1/candidates/hunyuan-mt.md)、[一代](../hunyuan-mt-code-v1/candidates/hunyuan-mt1.md)、[1.5](../hunyuan-mt-code-v1/candidates/hy-mt15.md)、[2](../hunyuan-mt-code-v1/candidates/hy-mt2.md)中三篇修改，一代保持同字节。32节24答案/7公式/15本地链接通过；[协议v2](../hunyuan-mt-code-v1/experiment-design.md)纳入裁判未知与数据同源分组。

旧202源锁、Lab155的4263文件、前批4候选与设计、站点/依赖/测试保持。下一按[adoption-next](../hunyuan-mt-code-v1/adoption-next.md)直接实施原创数据/语义评分和小模型诊断，再正式整合。全部家族/17方向/Datawhale逐篇及最终公开验收仍未完成；私有备份，不标complete。
