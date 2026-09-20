# 1108 小语言模型奖励训练：设计交接

2026-09-20。本批只完成设计、提纲、固定原创输入与代码复用调查。没有新建Lab、加载权重、实例化模型、前向、采样、backward、optimizer更新、GPU或下载。只新增授权的 `research/reading/rl-training-course-*` 文件。

## 审阅入口

- `rl-training-course-design.md`：范围、数据、完整目标、暖身/rollout/更新/选择/恢复/成本/失败边界。
- `rl-training-course-outline.md`：13节知识衔接、六题详解安排、12组必要检查。
- `rl-training-course-fixture-draft.json`：固定知识组、22类词表、种子、超参、129次拟执行预算。
- `rl-training-course-data-draft.json`：依据已写规则展开的全部90条原创题目和30个知识组，没有模型生成数据。
- `rl-training-course-reuse-and-resume.md`：直接复用与改编边界、16行rollout数据结构、half-rollout状态机、checkpoint字段、可选GPU条件。
- `rl-training-course-reading.json`：22份现有资料的实际读取范围/大小/SHA；全文与片段/索引分开，未把旧协作阅读计为本轮上游通读。
- `rl-training-course-design-inspection.json`：唯一标准库设计输入展开/计数检查；不是训练实验或作者最终验收。

## 拟固定运行

新初始化27392参数两层字符Transformer，直接复用Lab28结构。54训练/18验证/18测试：算式按无序加数事实组隔离，复制数字另分组。warmup90步、batch6；48条算式题做RL提示，一遍12批，每批4题×4回答、最多3token，每批更新2次。固定中心化组优势、不除std、clip±0.2、分母48、固定SFT reference的22类精确词表KL系数0.02。它是明确列出条件的教学配方，不冒称某论文的完整实现。

第5批完成第1次更新时保存pending，因此累计9次RL更新、恢复还要15次。保存真实mask、old logprob、奖励/A、reference、Adam、所有已用RNG和数据游标；恢复不重新采这一批、不重新定义old。主运行192份回答，恢复额外112份；合计90+24+15=129次拟backward/optimizer，0额外FD/训练种子搜索。第一批代码流程、下一批随机轨迹和最终完整状态都有具体核对位置。

复制任务中，训练6个数字是已练旧技能探针；验证/测试复制数字是新数字迁移，不能混称旧能力。RL只用算式。4个验证检查时点按算式正确数/NLL/最早时刻选择，候选含起点；写完选择身份后只测暖身与选中模型，身份相同去重。未加载Lab30/54权重或旧测试，旧Lab54用户题面与新90题的精确交集静态检查为空。

## 已核与未核

静态检查首次通过：54/18/18、18/6/6知识组、108/36/36助手目标、训练522输入位置/轮、27392参数公式与数组账。全部90题ID/prompt唯一、字符在预先语法词表内、同事实不跨划分。fixture/data/check JSON保留明确设计状态，没有任何真实训练指标。

尚待root审批固定配方、Lab路径和执行预算。有限采样可能全同奖励，或warmup尚未学会结束；不能承诺一定改善，也不能用KL/动量造成的参数变化冒充奖励有效。设计明确要求记录混合奖励/非零优势和真实参数变化；无信号时如实报告，不改seed/数据/预算追指标。

可选单卡只写同任务/模型/预算、float32、设备移植及CUDA RNG/环境条件，不执行、不租用，也不预设更快。CPU与GPU之间不作逐位恢复承诺。本批没有另建通用冻结/回放工具，实施优先复用现有模型、游标、标签和checkpoint设施。

## 实施前澄清已纳入

root/KL提出的两处合同已补入design与reuse-and-resume：评分用N/T/F/C及四互斥状态，明确空EOS、合法错答案和截断的不同分母；pending第5批inner1绑定size48/batch4/cursor20/epoch0、order[16:20]四题、9条历史、真实连续mask、EOS位置、已保存reward和组均值/A。按固定seed在独立stream中只核提示顺序，不采答案，不重算新old，不保存旧actor全权重。没有增加检查组或实验运行；仍等待root明确分配Lab65/实施路径。
