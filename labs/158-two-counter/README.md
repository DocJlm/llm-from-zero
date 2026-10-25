# Lab158：预算说还剩两步，真的只用了两步吗

两格计数器从A=2、B=4出发，先给A加3，再交换两格，最后令A=A+B。每步对10取模，终值应为A=9、B=5；校验值(A+3B) mod 10为4。这个任务用一个小状态表就能独立核验，适合观察“最终答对”“轨迹完整”“遵守预算”为什么需要分开统计。

当前已实现数据、独立评分、输入词表、逐token审计、解析参考与脚本控制演示。新增原创小decoder、SFT诊断、完整状态恢复和输入专用神经包，见[神经实验说明](NEURAL_GUIDE.md)。本文数据层的完整通过只是算术或脚本对照，不是Seed-OSS成绩；真实短模型各条件仍0/16。CPU至多GPU计划见[原始设计](../../research/seed-oss-primary-v1/experiment-design.md)，实现澄清见[AMENDMENTS_01](AMENDMENTS_01.md)与[AMENDMENTS_02](AMENDMENTS_02.md)。

## 任务与划分

六种操作分别给第0/1格加1或3、交换两格、令第0格取两格之和。`generate_data.py`直接操作二元整数；`independent_score.py`另用100状态的转移表，不导入生成器、控制器或神经模型。

`data-v1/full`有train2048、validation256、test256、length_ood128、combination_ood128，共2816题；40题诊断是对应划分原行的16/8/8/4/4子集。常规长度4–12，长度OOD16–24；组合OOD含预注册的SWAP/SUM0/SWAP，其他划分排除它。组合OOD自然偏向更长程序，不能把未经分层的差异解释成单一组合能力差。

内容族由初值和有序操作计算SHA256，变量名和题号不参与。常规按该hash分桶，跨划分没有相同内容族；它不去重所有语义等价程序。输入只有题号、版本、初值、操作和变量名；真值另存，编码器不读取题号、hash或参考答案。另有16对/32条干预输入：改初值4、改操作4、添加两次交换4、改预算2、改变量名2，全部在完整数据之外。

## 输出与三本账

原始事件存`seq/kind/token_id`，kind为prefill、generated或forced。只有generated可选带真实logprob；预填和强制均不能冒充采样。响应还锁定`id/input_hash/policy/source_kind/stop_reason`。

直接回答的语法为`ANSWER 9 5 4 EOS`。完整轨迹可写`THINK STATE 5 4 SEP STATE 4 5 SEP STATE 9 5 SEP ENDTHINK ANSWER 9 5 4 EOS`。中间可写`REFLECT 5 ENDREFLECT`，其中5指REFLECT出现之前已生成的思考token数量，声明自己也消耗token。

审计器从事件独立计数。它把生成总量分为思考、回答、EOS和其他；反思声明是思考的子集。预填、强制另列，截断和错误保留在输入分母。`fixtures-v2/cases.json`有一个故意自报2、实际已用5的反例，误差3；没有自报时误差为空，不填0。

S只在输入提示预算；F在实际计数到达预算时插入结束思考和ANSWER，预算0直接插入ANSWER；H只按总输出量截断。F可结束半条状态，独立记录片段，绝不伪造那一步已经算完。更多细节和0预算预填见澄清文件。

## 从命令运行

只需Python标准库。在本目录运行，输出位置必须不存在：

```powershell
python -B counter_cli.py data --seed 17 --out data-new
python -B counter_cli.py reference --inputs data-v1/full/test/inputs.jsonl --out reference-new
python -B counter_cli.py controls --inputs data-v1/diagnostic/test/inputs.jsonl --out controls-new
python -B fixtures.py --out fixtures-new
python -B score_cli.py --inputs data-v1/full/test/inputs.jsonl --responses reference-new/responses.jsonl --out score-new.json
python -B test_counter.py
```

`reference`只从输入做解析计算；`controls`使用知道精确答案的脚本，测试外部控制路径。13个条件是U以及S/F/H各4档，完整记录每条事件和评分。U/S/F总生成上限128；H总上限0/16/32/64，不能删掉H被截断的题再算正确率。

独立评分默认核对U/128条件；其他条件须由调用方明确指定，例如`--mode F --thinking-budget 16 --max-new-tokens 128`。评分器不从响应的自报条件反推请求，声明与请求不一致时该题失败。当前结果在`references-v2`、`controls-v2`和`fixtures-v2`，旧v1与修正前源码保留为过程证据。

未知或重复响应ID使提交总成功率为null；缺失、错误格式、超时、错误答案、写完数字却缺EOS都保留在全分母。单题会同时显示answer_correct和format_ok，避免将可见数字正确误当成完整回答已经交付。

## 验证范围与后续

29个测试方法覆盖600个单步和21600个三操作组合、计数与来源边界、缺失/重复、截断、强制转换和请求条件绑定。2816题的完整轨迹/直接答案均经独立评分，三种错误答案字段及缺EOS四类负对照各2816条；24个数据文件重新生成逐字一致。输入最长40、参考输出最长103，词表38，详`input-contract-v1.json`和[数据审计](../../research/two-counter-data-v1/data-audit-v2.json)。

独立均匀猜三个数字的精确成功概率为1/1000；先均匀猜A/B再算校验值则为1/100。这是解析概率，没有声称随机语言模型达到该分数。

可下载/复制[6成员独立评分包](portable/two-counter-score-v2.zip)。它仅含评分器、公开协议、说明、许可和SHA清单；项目外对13个条件各16条输入，以原ID和改ID分别重算，共26次正对照评分，完整结果一致；另16条篡改控制条件的响应全部被拒绝。它是评分包，尚不是神经推理包。

小模型与12/5+7恢复、完整运行计划、分项/配对报告和可恢复推理队列已完成小规模核验，见[运行层说明](RUN_GUIDE.md)。下一步接正式页面和交互。完整三seed/GPU仍为设计，默认不下载36B权重、不采购云GPU。

## 来源

任务、数据、词表、评分器和控制脚本为本项目原创，沿用根目录`LICENSE.md`的CC-BY-NC-SA-4.0。Seed-OSS模板与预算路径用于提出教学问题，未复制其数据或权重；原文采用范围见[阅读记录](../../research/reading/seed-oss-primary-v1.md)。没有将脚本输出、结构检查或本任务成绩记为上游模型复现。
