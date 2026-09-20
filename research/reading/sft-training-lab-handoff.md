# Lab54 与1003候选交接

完成范围：固定CPU SFT、数据与词表、完整恢复、结果/原始坏输出、新协议核查、1003完整候选、来源和修补历史。未改正式docs/旧Lab/原设计，未提交/推送/部署。等待root独立审校和网站接入；不把本批局部完成说成整书验收。

## 入口

- `labs/54-small-sft/README.md`：运行与复算说明。
- `labs/54-small-sft/{protocol,train,reports,checks,verify_saved}.py`：完整实现及检查。
- `labs/54-small-sft/{config,vocabulary,sources}.json`、`data/dialogues.json`：固定合同和原创数据。
- `research/reading/sft-drafts/small-sft-training.md`：`course-small-sft-training` / order1003，建议接入`docs/zh-cn/course/10-finetuning/small-sft-training.md`。本代理没有执行接入。
- `research/reading/sft-training-lab-implementation.md`：实际来源范围、命令、失败修补、全部结果界限。
- `research/reading/sft-training-lab-freeze.json`：冻结清单；`sft-training-lab-freeze-verification.json`是落盘后重读并实核全部SHA的结果。

## 正式模型与数据身份

| 内容 | SHA256 |
|---|---|
| 已批准设计freeze | 627429e95c63271e851a799c1a41c439f9ba529f2d3fd79dcd75ddfacc08b47b |
| 对话原始字节 | a0a26dace49b3e0eab9af2261f71fe9851326eb699169004607e63b1c201a79f |
| 325词表 | 04e1cccae80751b6f2a6aa009dce0f123275a5d2a077b2c9a28ba8744b4058cf |
| 扩表起点tensor | f4dbf7d02e778f7a3560fe408677099e1b42c6fe690775ffd2caf57ed02405d7 |
| full100 tensor | bf232d564b7d8aab3292df2c1694b07236790b03dcc7df37ae70f35c38e6883f |
| assistant40 tensor | 92b240989227398fcc928c2b3c03e1a99ba117e504bcf141e7367324acbdffd4 |
| 原始comparison-v1报告 | 71eb084ca2684a0a37b9439b06ddd174286dd698ef34d22957007aa103bc121c |
| 当前comparison-v2报告 | d9bfe78f319382fae9ec5265bd2467e0db96051c0130825bb71992adc392bd9c |

每个具体文件身份以freeze实核为准；tensor身份有定义，不等于torch.save容器文件SHA。

两支正式训练各执行一次240步；每支另新进程83+157用于恢复检查。full-v1/assistant-v1永久保留。原首次盲测与选择身份是comparison-v1，不是事后元数据修补后的v2。

## 必须保留的修补历史

13组检查第一次只有测试oracle精度失败；未改训练算法。后续13/13通过，无skip。verifier第一次seed键路径错误也如实归档。两次属于机械错误，未改seed/数据/预算。

assistant推理文件的lineage曾误写full，原权重和报告分支身份正确。当前reports修好；原reports/verify与v1输出仍在。实际已发生v2同权重重算，随后逐字段验证所有数值/180输出完全不变；v2的evaluation_history明确标为事后修复，指回v1最初selection。详见`lineage-repair.json`和原字节归档。不要把v2的元数据时间描述成首轮盲测，也不要删去已经发生的重算。

## 实际验收与关键结果

- `checks-v2.json`：13组通过；单/双轮shift、EOT、右PAD、用户梯度、18种错检查点、目标计数、空/超长/角色/覆盖边界。
- 新USER输入行和EOT输出行两个固定方向差分误差分别1.48e-10、2.18e-12；不做每参数穷举。
- `verification-v1.json`：实际独立进程恢复首次发生，命令与输出保留。两支83/84/85/240完整逻辑状态逐tensor相等，foreign-cwd/拒覆盖、重复restore不改输入。
- `verification-v2.json`：原消息独立协议+标准库聚合，816新目标、4696旧目标、180生成，最大聚合差4.55e-13；复用现有恢复包，不假称又运行83+157。旧Lab30 manual_forward28—53行是固定复用，不称新独立Transformer。
- 作者稿2段完整Python实际执行（第二段独立一步更新），39公式/6题详解、固定算术/内容-EOT分项和正式交叉链接通过。检查范围不是全站/移动端验收。

新test NLL：起点5.740968、full3.364395、assistant3.665302；三者原文/UNK规范化EM均0/12。两支选中模型训练集原文EM11/36和3/36，验证0/12。full新test5/12协议异常，assistant0/12；两支EOT12/12但均无正确答案。

正文显式对照内容/EOT：full总NLL较低来自EOT改善，正文平均4.482589反高于assistant4.419604。全12个测试输出按数据顺序列两模型，不挑好句；所有180轨迹在报告中。第二轮使用gold-history，不声称自由双轮成功。

旧24篇都是原训练域留存探针；保留原283映射、UNK/EOS、32窗口和原分区名，扩表后325类分母不缩回。不能把旧test名称当本轮新test或把NLL变差换成通用遗忘率。

## 尚待root完成

独立审校收口、正式1003接入及网站构建/搜索/导航/公式/移动阅读验收、私有GitHub备份。无需补云GPU或为了好输出再调训练；现有坏结果正是本次固定实验的结果。作者路径后续如需改动，须保留当前freeze及新修订身份。
