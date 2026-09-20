# Lab57 与1009设计交接

2026-09-20。设计已获root审定，批准记录另存`merging-lab-design-approval.md`。冻结时尚无候选前向、合并、指标、Lab实现或完整章稿；设计输入可以随真实状态备份，不计成品。

- 具体协议：`research/reading/merging-lab-design.md`。
- 1009详细提纲与六道详解要求：`research/reading/merging-lab-chapter-outline.md`。
- 原创fixture：`research/reading/merging-lab-design-fixture.json`，SHA256 `69c1a10f927ed068d09b71b19804308a66cefdf32ed4ee8e98fcdaafa530fe54`，原字节保留。
- 实际来源使用：`research/reading/merging-lab-source-use.json`，11份研究笔记全文；本輪只直接读Soups p3、TIES p4/p5、DARE p3这4个完整原页TXT+PNG，不冒称重新全文读四篇。
- 设计冻结：`research/reading/merging-lab-design-freeze.json`。复核命令：`.venv/Scripts/python.exe -B -X utf8 research/merging-lab-design-closeout.py verify`。

输入是9参数精确有理数网络、3份明确人为构造权重、4组各16条的公开合成规则样本，共64个不重复坐标对。没有训练过程，保留组是初始策略探针；程序最后留出不等于作者盲测或自然语言知识泛化。数据/权重/源码身份在之后实际实验中须绑定。

计划25个验证评价记录，17个事前单模型候选，12个固定最终比较项。DARE的seed5701可选，其他3seed仅说明验证波动；TIES的精确保留/平票与论文/现代工具差别明确。Fraction保持合并/前向的精确零和，CE单独使用稳定float公式。整体不用GPU、训练、权重下载或上游工具执行。

本轮实际只执行fixture生成与元数据检查（3来源、9参数、四组各16条、64不同坐标、17候选身份），以及台账/哈希；没有提前看候选效果。输入不随之后结果修改。按批准范围进入实现、正式固定运行、完整1009、适当独立审校后再另批交接。
