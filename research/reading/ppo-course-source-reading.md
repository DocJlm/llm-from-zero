# 1105 / Lab61 设计前实际读取范围

2026-09-20。本人 `/root/olmo_lab_review/llama2_appendix`。这是来源与教学接口记录，不把协作者全文研究再算成本人重读全文；本轮没有新增下载、模型或上游代码运行。

## 已完整读的协作笔记与教学内容

- `rl-foundations-primary-paper-notes.md`：完整阅读 Williams/PPO 教学笔记、实验条件和已知未读边界；论文原文的全文阅读归该冻结研究作者。
- `rl-foundations-primary-code-notes.md`：全文；第一次合并输出在代码笔记后段被截断，随后单独读完全文。核 old logprob 保存、GAE/return 分开、同批标准化、clip fraction、旧Gym边界与早停调用顺序。
- 正式 `learning-from-scores.md`：全文，六题和两代码块；学习助手 A/B 的奖励例及小树沿用知识，不再重复做完整策略梯度推导。
- 正式 `policy-gradients-from-expectations.md`：先读1—240行，再读241至末尾全文；Lab58已有实际SGD/恢复，因此新机制实验不为展示“更新存在”而重复训练。
- 1103候选全部659行、Lab59全教学源码和六题已在刚完成的本人独立审读中逐行完成，本轮沿用该记录；另读正式1103的标题索引及root修订的共享梯度/附录/损失方向段，**不记作正式版又一次全文阅读**。
- `research/curriculum-reinforcement.md`：读取1101—1112设计表与实验安排、相关进度记录；本轮1105不提前写1106组相对变体。

## 本人新回读的一手原页

固定 PPO arXiv `1707.06347v2`，PDF SHA `e78feadadbdbb0b601b3c2bcc81404722cd431a489b307545f9b7bea1e8c4f5b`。目录 `.references/rl-foundations-primary/ppo-v2/`：

| 物理页 | 实际形式与范围 | 与本章有关的观察 |
|---|---|---|
| 1 | plain-001全文 | 从交替采样/多轮优化引入；不把摘要的“下界”脱离后文宾语照搬 |
| 2 | plain-002全文 |普通PG重复旧轨迹、TRPO平均KL/惩罚背景；实际约束与理论最大KL不同 |
| 3 | plain-003全文 + page-003原图完整看 | 式6/7及Figure1两边平台；min是不超过unclipped surrogate，不是自动真实回报保证 |
| 4 | plain-004全文 | Figure2 caption是Hopper第一次更新的插值；§4 adaptive penalty规则，不等于clip或reference |
| 5 | plain-005全文 + page-005原图完整看 | 式9、截断优势与Algorithm1；原图式10/11尾指数印成T−t+1，与从t到T−1共T−t项应有的末指数不符。本章沿1103已核有限和，不按印刷索引抄错；不展开成上游勘误目录 |
| 6 | plain-006全文 | Table1的7任务×3种子/1M timestep、末100回合归一化、无共享/无熵条件；0.82不是82%正确率 |
| 9 | plain-009全文，参考文献条目 | 实际读了引用入口，不把条目所引论文计作全文 |
| 10 | plain-010全文 | Tables3/4/5；MuJoCo/Roboschool/Atari预算和熵条件不同 |

未重读物理7、8、11、12页，未在本轮重新看Figures3—6或Table6全部成绩。不称本人重新通读PPO12页；首轮完整图表阅读在协作者原研究包内。

## 本人新回读的固定官方实现

OpenAI Spinning Up commit `038665d62d569055401d91856abb287263096178`，目录 `.references/rl-foundations-primary/spinningup/`：

- `docs/algorithms/ppo.rst` 全文，包括符号分段、早停说明、算法伪码、保存对象介绍及references；没有跟随所有外链扩张调研。
- `spinup/algos/pytorch/ppo/ppo.py`：读1—90及216—340行，未读中间完整参数文档与末尾全部日志/CLI。实际范围包括buffer保存、finish_path/get，actor/critic loss、optimizer、早停、rollout边界。默认80次是该实现整批buffer重复，不是原论文的固定epoch；entropy仅作日志；KL在下一步前检查而不回退。
- `spinup/algos/pytorch/ppo/core.py`：读108至末尾，MLPActorCritic与step/act；两个网络分开、采样在no_grad内。其余categorical/Gaussian模块本轮依赖已有源码笔记，不新增本人全文声明。

上述没有执行、安装或加载上游，没有环境/API/GPU。

## 接入本人既有 TRPO / KL 研究

`trust-region-primary-kl-notes.md` 与 `trust-region-primary-trpo-notes.md` 来自本人上一限定研究：博客全文、TRPO16页含证明/附录/全部图表、指定历史实现的真实范围见旧freeze和reading-ledger。本轮在写作接口中复核笔记，不重算51项原算术，也不把旧全文再计入新全文。

1105只需要重要性比率、最大/平均约束差别、clip没有硬约束和old/current/reference角色；1104负责KL估计值与梯度的完整推导。本章无需把TRPO历史实现的线搜索问题重新写成面向新手的排错清单。

## 设计状态

两参数/六事件/三个固定快照是原创，数学手算先于程序。设计与fixture已固定并获root批准，但当前尚未跑实验或实现正文代码。稿件首次大段写入因工具JS字符串里的Markdown反引号导致语法错误，工具未执行、未产生稿文件；这是编辑工具调用失败，不是数值实验失败，也不计作求导或训练。

原设计的待审状态按制作时事实保留；批准另文件。后续实际代码/差分/保存检查必须在实施记录里单独记账。
