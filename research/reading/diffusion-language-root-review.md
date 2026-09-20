# 911 / Lab52：root完整审读与独立新条件检查

2026-09-20。root全文读911候选、README、交接及五份Python：mechanisms、oracle、checks、verify_saved、run。一次合并输出在第6节截断约290token，随后专门全文补读第6节，没有将截断当作已读。未修改Lab52算法、fixture或冻结报告。

本章基于此前已冻结的LLaDA/Dream研究。root本人已全文读LLaDA v3和所选代码；Dream全文记录来自协作者，root已读其完整笔记/检查及限定原页/代码，范围见旧Dream root-review。本次没有把这些重新算作一次完整原文阅读。

检查了1/t与固定长度/实际mask数的区别、空集条件化、uniform mask-count的积分系数、有限时间逆边缘不等于联合、候选confidence导致的选择偏差，以及CART可见域与分母。原稿六题的条件、计算和作者固定结果相符。同位/shift对齐和双向/因果可见性分开，提示/EOS/PAD与打包边界解释完整。99项作者检查/584坐标/11重放沿用已保存实际结果；root没有为了增加数字而重复未改变的整套作者运行。

root另写 `research/diffusion-language-root-check.py`，seed52917，B3/T7/d4/dk3/dv2。参数范围比作者主fixture宽，文档布局不同，第三行全PAD；目标7个、遮盖4个、回答3份。使用作者独立标准库forward，root另写损失归约，加入因果分支并对齐不同目标来源。两对齐×两可见性×四loss共16种，每种对8参数块及输入做一个独立方向中央差分，共144组。最大绝对误差 `6.518134226807248e-10`，门限2e-8；完整前向与标量差小于2e-13，整行PAD的输入梯度严格0。不是完整坐标差分重跑，也不是对token整数编号求导。

生成另换6轮、2/5/0空位、固定EOS后缀、不同temperature/eps与随机数带。12条调用路径逐步比对候选、概率、预算、画布和所有固定位置；两种policy标签在Bernoulli规则下不改变选位，所以不是12种不同算法。完整结果在 `diffusion-language-root-check.json`。没有真实模型训练、质量比较或性能测量。

复制前验证作者28份冻结文件字节数和SHA，包括原稿；正式页仅把6个折叠容器换为统一details标签、按手机宽度分行8条公式，并把注意力的mask记为M后紧邻说明允许0/禁止负无穷和全PAD处理。新增一个inline公式，最终139处数学。作者稿、设计和运行保持原状。网站检查另见 `../diffusion-language-site-review.md`。
