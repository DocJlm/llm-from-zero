# 来源、复用与实际范围

- 架构问题来自[MiniMax-Speech技术报告v1](https://arxiv.org/abs/2505.07916v1)：可学习说话人条件、参考／目标不同、可逆潜在密度与后续Flow Matching、条件向量适配。研究逐页观察在research/reading/minimax-speech-primary-v1.md。本包不包含上游源码、论文图、演示或检查点。
- 版本边界：报告对应Speech-02-HD；Turbo与后续2.6／2.8不从这份报告推断内部配置。本包微型网络、8维控制特征、数据及程序信号均原创，不是MiniMax复现。
- [固定多语种测试集](https://huggingface.co/datasets/MiniMaxAI/TTS-Multilingual-Test-Set/tree/072144006475d33f8263481ab465c00747fe2c74)只作为数据分母案例；24语/2400请求、粤语62/38和葡语70/71重复来自实际文件核查。原文和录音不进入便携包，其CC-BY-SA许可与本包许可独立。
- 32组规范化规则来自[同步语音接口](https://platform.minimax.io/docs/api-reference/speech-t2a-intro)2026-10-23所读范围；它们是离线规则，未调用服务。
- I/O严格JSON与检查点验证思路复用本项目Lab142，扩展为可训练参数筛选、阶段及父检查点合同、不同学习率和冻结边界。新CNN、prefix遮罩、仿射耦合、潜在速度网络、PVC均为本实验实现。
- 采用PyTorch2.9文档的[MultiheadAttention布尔遮罩](https://docs.pytorch.org/docs/2.9/generated/torch.nn.MultiheadAttention.html)与[张量状态序列化](https://docs.pytorch.org/docs/2.9/notes/serialization.html)约定：True表示禁止读取；保存state_dict、显式weights_only加载，并在载入前核结构。weights_only不代替项目自己的合同验证。
- 有限诊断、短CLI训练、单样本生成、完整训练和真实语音听评分开。新程序信号未实际试听，旧Lab114材料B确认不能转移到本包。音色参数不是人类身份属性。

完整训练、真实模型与GPU是设计中可选执行路线；没有默认云GPU费用。已有原始状态及失败/警告保留在research/reference-voice-lab-v1，不将短检查写成质量成绩。
