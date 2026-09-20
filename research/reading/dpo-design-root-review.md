# Lab55 / 1007 设计审定

2026-09-20。root全文阅读 `dpo-design-lab55.md`、完整fixture、handoff和标准库静态验证脚本。以 `dpo-design-root-intake.py` 核六份设计产物与七项只读依赖；冻结SHA `c4713de6f8e1cc7dff15dcb5f0b8f99e5df7e4c7b93234795ed5c1173cb24aee`。未实例化模型或运行840差分，本次只审设计。

允许按原设计进入 `labs/55-dpo/` 实现与1007完整候选写作。先修1006现已正式接入，id为 `course-preferences-reward-models`，路径 `/zh-cn/course/10-finetuning/preferences-and-reward-models`；网站验收由root负责，作者不修改docs。

闭合三候选的Gibbs例与实际LM回答空间分开；840参数、seed5501、固定head扰动、四pair/30目标、SGD .05一步及所有容差保持不变。按pair平均而非1006的按题平均须明确。右PAD成立依赖因果结构且有效目标在前，输出PAD类别仍在softmax内。预先固定非零margin能避免零初始化掩盖梯度符号错误。

按17参数张量分块执行全部840坐标标准库差分，保留每块最大差和实际耗时；不因运行时间偷偷减成方向抽检。640logit梯度另核，不冒充模型参数差分。只承诺确定性一步的step0/step1恢复，不推广为含生成/worker/多卡的生产训练恢复。诊断输出按实际记录，不为得到loss下降更换数据或种子。

本授权只完成已批准课程的本地实现；无上游执行、网络权重下载、收费GPU或公开部署。设计原件保持冻结，后续发现实现问题保留旧报告并在新维护记录说明。
