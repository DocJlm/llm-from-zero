# 来源与改写边界

- Ministral 3报告v1：https://arxiv.org/abs/2601.08584v1 。采用级联初始化、固定教师、剪枝和分布恢复的教学问题，不声称复现未公开训练配方。
- 九变体官方集合：https://huggingface.co/collections/mistralai/ministral-3 。采用版本区别与参数/长度字段；没有打包模型权重或上游代码。
- Transformers v5.21，commit dded62b5e641816d552098b1b8de578d17121740：https://github.com/huggingface/transformers/tree/dded62b5e641816d552098b1b8de578d17121740 。注意力投影、Q位置温度、图像块/标记与资源解释的核查依据；其代码许可Apache2.0。本包使用原创标准库公式，不导入该框架。

制作台账为research/reading/mistral-successors-primary-v1.*和ministral3-adopted-v1.*。报告/采用源码的阅读与AST诊断不重复记为本包神经训练。原始快照留在.references，未收入此独立包。

门店数据、语法、规则、独立评分和有限算例由本项目原创。原设计中的RMSNorm初始化和校准合同是教学选择；不把未披露细节补成原模型事实。来源链接用于查证，核心解释在README与DESIGN中。
