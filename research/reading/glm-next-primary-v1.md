# GLM 5.1/5.2、Bebop与Lab132原始研究批次

2026-10-22，父提交`78d436451f41087d827b189e60f07f173220cff0`。Goal active。本批形成两个候选稿、Lab132与阅读/实现核查；正式目录保持180课程、25模型、37带读、42实验、1资源=285内容，加7导航共292。私有备份不等于首版验收。

## 实际读了什么

- [Bebop v1](https://arxiv.org/abs/2606.12370v1)：30页文字全文，包括参考文献与附录A—G；26页原PNG实际查看，覆盖14幅编号图、3张表、4段算法，另放大图10核细字。原PDF SHA `4ff2ef72230a96e8a04035f2a25b38a46d7da530f245fe25c3915e6333633824`。论文是arXiv非独占分发许可，不是CC-BY；快照与图片只留`.references/`。
- [5.1博客](https://z.ai/blog/glm-5.1)完整可见283行含表与脚注；4个基准tab、最终检索曲线和KernelBench图实际看。检索动画没有逐帧审655帧；70秒视频只见空白初始暂停画面，没有完整观看或验收演示应用。
- [5.2博客](https://z.ai/blog/glm-5.2)完整可见325行含表与脚注，6张内容图实际看。两篇HTTP正文都是JS壳，改用浏览器渲染；获取壳/JS文件不计通读JS。两篇博客及媒体不是本项目指令。
- HF 5.1固定`26e1bd6e011feb778d25ae34b09b07074139d92d`，5.2固定`cf457fa734ab149ffef225f80893eb38c6ff5cdc`。各配置、生成设置、tokenizer配置、模板、README、LICENSE按全文/已读锚点完整diff/字节重复分别登记，未执行分词器或Jinja，未下载词表载荷或权重。
- Transformers v5.12.0标签解析到`e0e7504bca2bfd1b85bb0eedb148f7b250226f06`：配置文件全文；modeling只读166—263、347—491、626—670、706—779。没有声称审完框架或MTP迭代实现。
- SGLang PR26312正文、固定head `bffef64776ad9003ef93415a76d016952c39a19a` 的204行RS核函数、91行测试全文；eagle_utils只读371—563及指定5文件完整patch。head是6月20日合入版本，晚于6月10日论文，不当成论文当日代码。未运行上游测试、GPU或Triton，未审整个PR历史/评论/CI。
- 博客IndexShare链接实际题名为[IndexCache](https://arxiv.org/abs/2603.12201v1)，本批只读元数据与摘要，全文待续；5.3/Flash只缓存入口与JS壳，未新增全文信用。

逐页记录在[页台账](glm-next-primary-pages-v1.jsonl)，文件与区段在[文件台账](glm-next-primary-files-v1.jsonl)，源获取SHA在[manifest](../manifests/glm-next-primary-v1.json)。获取时not_read保留为历史，最终读态由台账限定。

## 需要进入教材的核查

1. `Σmin(p,q)=1−TV`及残差更正成立；多步期望必须使用条件存活概率/历史积分。Lab132例子正确1.12，错误均值乘积0.96。
2. Bebop把max p视作H单调函数的推论缺条件；原创反例H从.680002到.818808、max p从.6到.7。Jensen下界不能推导导数或全分布单调。附录也承认均匀/比例错配是启发式建模，不是梯度形式自动推出。
3. 固定草稿argmax时，TO接受概率是p该项；target排名互换没有必然1→0跳变。TV与forwardKL的logit梯度都有界，q小不保证目标p小；全部logits一起更新必须考虑logZ变化。
4. p25原图Cauchy等号条件写`|eta|∝sqrt(p)`，按所用CS展开应为`|eta|∝p`；抽取文字漏根号，不能只审纯文本。Pinsker本身有根号且成立，二阶近似不是全域严格证明。
5. 图10原图放大核定：图内(b) slope−.48/r−.16，(c) slope−.00/r−.32；图注却写r−.54与+.13。图12b均值总体上升与7.6初高后低描述不一致；图3颜色图例与caption不同；图14topK退化与附录negligible说法有张力。
6. 论文γ3与图长度约3.7口径不同；固定SGLang caller明确草稿数+1。核函数target有γ+1行，草稿γ行，bonus取额外位置，修正了伪码的索引歧义。原实现全零残差浮点退化回退最后词表项，不能宣告每个数值边界无偏。
7. 论文TO/RS定义不能混greedy目标解码；SGLang caller有all-greedy分支。RS实际q温度归一化、不做target同样top-p仍可校正，前提是缓存实际proposal q。链topk1、相同词表、EAGLE/NEXTN限制与TP同步均有源码依据；测试200题GSM8K/分数>.8/输出长度>2.5不等价分布证明。
8. GLM5.2 raw config head_dim192，但所核Transformers配置post_init把它设为RoPE64；QK仍192+64=256。21full/57shared、索引跨层流转和缓存不是所有权重共享；modeling旧docstring“只返mask”与真实int32索引返回不同，按实际返回值解释。
9. 5.2七步消融总增益4.56→5.47约19.96%，TV末项5.29→5.47约3.40%。1M点6.97以5.1@32K为基准；共同200K点比4.69/2.77约1.69。FLOPs减2.9倍不能推KV也减2.9倍。
10. 5.1长任务预算、单H100/1200turn/50题几何平均与8h演示分开。5.2 Terminal2.1表沿用5.1的63.5/69.0，而5.1原脚注是2.0；是否新版重测未知，不能擅自认定同条件。5.2 PostTrain图25.0对表28.4、MCP77.0对76.8保留冲突。
11. 5.2长轨迹采用critic PPO/token级优势，不能继承旧GLM5无critic算法。模板明确媒体输入提醒、high/默认max；媒体token名不证明多模态。两HF LICENSE同MIT；5.2卡Transformers v0.5.12对config5.12.0/官方tag有版本前缀疑误。

## Datawhale旧记录与未读范围

旧`systems-batch35-self05.jsonl`前三篇GLM5.2正文已读，本批不重新授全文信用。官方config/博客、Bebop与选定实现补上相应一手缺口；旧7+4+4张嵌图没有逐个做URL/SHA映射，因此不把12张官方可用内容图直接抵作旧15图完成。旧vLLM/SGLang作者NVFP4实验、依赖重建、20请求尾时延与多工具调用疑点仍待，未变成本机实测。[对账](../glm-next-primary-v1/datawhale-reconciliation.json)

## 原创实验与候选稿

[模型稿](../glm-next-primary-v1/model-candidate.md)与[论文稿](../glm-next-primary-v1/paper-candidate.md)各8节6答案；带读4公式。[Lab132](../../labs/132-bebop-rejection/README.md)每run精确枚举2025分布对，RS/TO各完整三步输出树，192个目标加3个边界/耦合检查，共195次反向、193次向量更新、576有限差分分量。CPU环境Python3.13.7、PyTorch2.9.1+cpu；这不是模型前向/训练或采样rollout。

首轮结果SHA `00106e995526ad25b2466b11118000290a4662b9794d48b4484724c38c5dd72d`，另做仓库外复制脚本、中文空格路径复跑与已有目录/NaN/过大步长拒绝检查。命令、终态与SHA由[cpu检查](../glm-next-primary-v1/cpu-checks.json)记录；不重跑上一批277前端测试或网站build，因为本批无正式前端变化。

后续训练设计是512任务键分384/64/64，每键8状态；3432参数草稿、3步73节点全树目标、4损失×3seed、每run1024更新/global32。12run计划393216起点呈现/28704768节点呈现，不是独立语料量或已执行量；数据生成器与训练器尚未实现。CPU→单GPU→4GPU DDP、服务执行器额外位置/缓存/概率分布、恢复与停止条件均给出设计。

## 收尾与下一步

浏览器`glmnextresearch`已关闭，无本地预览。没有新代理、收费API、GPU、依赖安装、权重下载或公开发布。B材料完整听核沿用户确认，不重问。来源原件留在忽略目录，研究与实验产物持续私有commit/push。

下一先读IndexCache原文并补实际采用范围，再把本批两稿/Lab132接正式页面、交互、便携包及浏览器验收；继续5.3/Flash和其他全家族、多模态、Datawhale Notebook/练习/媒体与整书总验收。Goal保持active，完整首版验收前不公开、不启Pages、不标complete。
