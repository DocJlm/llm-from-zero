# 1007 / Lab55 根代理审校

2026-09-20。作者原稿28bd1485…及其840参数实验已冻结；独立编辑全文审读、逐题核算和17项小检查后提出六处修改。作者新稿SHA `4dbed198102149593c94c252d725ad8255b02cf3c72f53a87b471d8ac3e6fc30`，root本轮完整读新稿、六题、三段Python、Lab55 README、check_examples.py；上轮完整读dpo.py、oracle.py、verify_saved.py。原始论文和官方源码的root回核范围保留在已有dpo-primary-root-review.md，不将本轮重复算作论文再全文通读。

原稿通过明确归档映射保留，新8项修订、原33产物/5依赖、独立编辑4产物/18输入均再次核SHA。详见dpo-root-intake.json。报告固定为cpu-formal-identity-v2，SHA `cc5281bda7c31f56a4987cad1214ac1fded0c7dce92a76c2f880433d1af83b3c`；首次完整结果、元数据失败的partial checkpoint及源码修复历史都保留，没有覆盖旧数值。

根代理独立核查脚本dpo-root-saved-audit.py没有导入Lab55 helper：从原始prompt/response四对数据重建输入和外部单次shift，使用固定Lab28网络，以逐token CE汇总负NLL，再经BCE-with-logits构成偏好目标。对全部840梯度坐标和SGD结果的最大差分别2.22e−16、2.78e−17；额外四条全模型方向差分最大3.31e−11。reference无梯度；身份补丁前后所列数值字段完全一致。该审计复用已审Lab28网络，不能冒称新写了第二套解码器，亦没有另跑正式训练或再执行作者全840中心差分。

作者标准库全模型前向、640输出logit解析梯度及840参数中心差分已通过；作者的保存验证器共享标准库oracle.network，换步长和遍历顺序重核840坐标。将其称作另一套独立模型实现会过度主张。13组行为测试、磁盘step0→step1完整状态重放、step1不重复更新、异cwd及拒绝覆盖的既有证据齐全，本轮无需再次跑这些未改程序。

正文解释了Gibbs最优分布的有限/正支撑/可归一化条件，同提示奖励常数的抵消，DPO隐式奖励与真实满意度的区别，以及原论文附录梯度符号问题。标签部分保留prompt最后位置预测首token、EOS有效、右PAD因果边界、pair均值与token均值的差别。实际0.69720661→0.48346173只是固定四pair的一次更新，不是泛化成绩。标量chosen概率下降、合法前缀树长度mean反号、固定参数β趋零均与大模型经验结论分开。

正式副本将两处“质量”改为明确的“概率增加”，另分行五条长公式；作者稿与实验冻结不改。网站验收另见../dpo-site-review.md。整个首版与全部来源通读尚未完成，本章通过不等于goal完成。
