# 原创内容与来源范围

四工序卡任务、离散语法、全枚举选取、两套求解器、诊断候选、独立统计和训练设计由《零基础入门大模型》项目原创。本包不含上游源码、真实业务数据或模型权重。

- [Magistral固定v1报告](https://arxiv.org/pdf/2506.10910v1)：第3–4页的奖励、组token归一、序列微批优势归一、裁剪与筛组，第5页以后异步生成与旧KV问题构成本实验问题来源。报告已经在前一研究批完整读过，本批复核相应段落不新增通读信用。
- [Small2506固定卡](https://huggingface.co/mistralai/Magistral-Small-2506/blob/ad2fce5b4113139e1877dcadfd826c9262ad8e8c/README.md)、[Small2507固定卡](https://huggingface.co/mistralai/Magistral-Small-2507/blob/b3583a426ca23186681c4297926dfe9219be6161/README.md)、[Small2509固定卡](https://huggingface.co/mistralai/Magistral-Small-2509/blob/a31cc96ab10cf19bc42c628fedf1e359e0853c49/README.md)：用于版本边界，不能用六月报告替代后续模型卡。
- [common固定V13实现](https://github.com/mistralai/mistral-common/blob/df71fdd07de23091c9fd1c57f91d6d8ae54479be/src/mistral_common/tokens/tokenizers/instruct.py)：结构化thinking chunk与普通字符串的区别；本包自己的TRACE不是其token协议。

实际阅读记录见项目research/reading/magistral-primary-v1.*与magistral-adopted-v1.*。上游快照在忽略目录.references，未随包重新分发。论文原训练系统和全部数值细节未公开，本项目明确选定的ddof、epsilon、窗口、toy ratio与小网络尺寸不冒称官方超参数。

原论文自然语言一致性由fastText判别，本包ZH/EN仅为显式标签。原论文格式与任务核验使用数学/代码规则，本包是独立定义的整数工序凭据；不称“复现作者verifier”。设计中的神经训练、完整tokenizer及异步服务尚未实现或执行。
