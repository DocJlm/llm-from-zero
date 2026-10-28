# 原创内容与研究来源

本包的交接单语法、撤销问题、世界生成、两套求解逻辑、错误规则、指标与训练设计均为《零基础入门大模型》项目原创。没有打包上游源码、模型权重或真实业务数据。

- [Mistral Small4固定配置](https://huggingface.co/mistralai/Mistral-Small-4-119B-2603/blob/a11f36bebf709121056b1dbcc943d1c6afbe494d/config.json)：引出共享专家/MLA与不同参数计数，不把本包小网络配置当其缩小复现。
- [Mistral Medium3.5修复记录](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/commit/c4be198050fb5789774a55b92ed697becfbf20ae)：说明配置字段可以影响长上下文，不作为本任务质量证据。
- [Transformers固定实现](https://github.com/huggingface/transformers/tree/dded62b5e641816d552098b1b8de578d17121740)：Mistral4的路由、共享分支、低秩缓存与RoPE是后续实验设计的核查依据；Apache2.0代码没有复制进本包。
- [vLLM固定实现](https://github.com/vllm-project/vllm/tree/5df63a7203cdb9328d824a27b682e77c7b9928be)：EAGLE融合/共享与后端路径差异用于资源解释，不据继承类名假定等价。

实际阅读与有限AST检查在research/reading/mistral-general-adopted-v1-phase1.*和mistral-general-backends-v1.*。原始快照仍在.references，不进入本包；这些已有阅读不因生成实验数据再记一遍。本包只使用Python标准库，不导入上述框架或调用外部服务。
