# K3三稿与Lab35：实际范围、检查和证据

2026-09-20。只修改`research/reading/kimi-k3-drafts/**`、`kimi-k3-topic-*`及`labs/35-kimi-k3/**`。旧研究、来源缓存、docs、共享构建均只读。原Datawhale余项未取消；本包不冒记全书或完整Kimi家族完成。

## 研究范围

本作者完整读取root的`kimi-k3-primary.md`、`kimi-k3-hf-primary.md`、`attention-residuals-primary.md`。基础范围仍按root原记录：K3报告47页文字全读、指定图像页；11份选定HF文件全读；AttnRes21页文字及指定图像范围。初始K3主笔记头部有早期“视觉未读”状态，其后HF专门笔记已经明确完整视觉源码范围；不把早期状态当最终进度，也不修改原文件。

本批另外实际回读：

- K3固定报告页4—7、10—15的全部提取文字，包括KDA/MLA/AttnRes/LatentMoE、per-head Muon、训练和MOPD/MTP。没有把这些页的文本阅读扩大为本批重看全部PDF图像。
- 固定HF `config.json`全文；`modeling_kimi_linear.py`第304—665行、第877—1089行完整文字（MLA、KDA、decoder、AttnRes及相邻方法），未导入执行。
- 独立AttnRes报告第3—5页全部提取文字；其余方法/证据通过root完整笔记采用，没有声称本作者又通读21页。
- 旧根代理证据文件不覆盖、不重新标为本作者实验，所需Lab35全部原创。没有下载词表/权重、执行FLA、完整HF模型或GPU核。

`sources.json`写明原始URL、固定版本、SHA、具体个人/团队阅读范围。4条直接来源SHA核对；HF manifest的11个文件只做哈希一致性检查，哈希检查不代表新阅读。

## 从实验到写作

先完成`k3_arithmetic.py`、`run_lab.py`、`check_examples.py`并CPU实际运行，再按结果写三篇。主要任务不是架构清单，而是让读者分别回答“缓存了什么”“同一个token沿深度读取了什么”“局部界限限制到哪里”。

MLA以已过latent归一化接口的显式小向量为输入，两个头/三个token/latent2/内容2/共享1/value2。展开路径形成真实K/V，压缩路径吸收K投影并先聚合C再乘V投影；同一mask、缩放和输出gate。独立标量Python循环计算每个内积和softmax，另有首token闭式值、梯度、因果扰动、前缀重算和置换条件。

AttnRes以`[S,T,D]`明确深度轴，RMS仅作用key、value原值。测试固定pseudoquery的输入依赖、零查询平均、不能跨token混合；块trace使用声明的常数子层输出，不伪装真实decoder；非整除尾块、空partial、embedding单次来源都有检查。online-softmax保存最大值/指数和/未归一化加权和，与大正负logit直接softmax对照。

KDA补足旧/新门在z0的差、16步倒数log范围以及两个键值顺序反例；用矩阵转移公式对照逐步delta写入。SiTU坐标界通过后续500倍投影给反例。资源按实际配置公式算：MLA指定BF16/B1/1M为展开1440GiB或条件压缩27GiB；KDA单份递归状态另明确假设float32则414MiB。均不作为生产内存或设备推荐。

## 实际检查结果

24项unittest方法全部通过。实际子进程原始输出保存在`labs/35-kimi-k3/validation/checks.json`。另实际对已存在输出目录调用CLI，退出1且`FileExistsError`，既有report SHA保持不变。首次记录拒覆盖时Windows错误路径按系统编码输出，捕获脚本UTF8解码失败；已为子进程显式加`-X utf8`，再次实际通过。该修正仅影响维护记录捕获，不改实验算法或既有数字。

主要实测小算术：

| 对象 | 实际结果 |
|---|---:|
| MLA两路径最大分数差 | 1.665334537e-16 |
| 最大概率差 | 5.551115123e-17 |
| 最大乘门输出差 | 1.110223025e-16 |
| 逐前缀重算与整段因果输出差 | 0 |
| AttnRes在线合并误差 | 1.110223025e-16 |
| z8/A0的Linear、K3逆保持率16步log | 128.00537 / 79.97317 |
| BF16最大有限数的log | 88.71893，仅范围账，非BF16核执行 |
| delta两种顺序最终状态 | [.8,.5]与[1,.25] |
| SiTU输入100、后乘500 | 99.93293 / 49966.46499 |

程序报告含全部原始小数组、输出、环境、精度和代码SHA；没有生成语言训练曲线、速度或能力成绩。

## 全文自审要点

三篇正文、18题详解与全部Lab代码已逐项自审。处理了以下会影响教学结论的边界：

- K2→Linear→K3按方法衔接，不把原Linear的无界门倒写成K3，也不删除NoPE下共享64维支路。
- 报告2.78T/104.2B/93层与配置69KDA24MLA；每12个完整decoder层形成8块，最终9来源；独立AttnRes子层计数不直接混用。
- MOPD由学生当前策略采样，教师评价对应token；并非教师轨迹的普通离线蒸馏。裁剪/stop-gradient保留，完整K2.5 RL目标未据引用擅补。
- per-head Muon解释与全矩阵NS不同；MLA线性结合律不能挪用于非线性优化器变换。训练QK裁剪、SFT/RL、QAT、MTP与发布config0分开。
- MLA27/1440GiB分别为压缩条件方案/固定参考展开payload，未假装在HF完整模型中实现压缩服务。前缀重算是结果检查，不是持久缓存实现。
- AttnRes零查询是平均、key norm不等于value norm、参数query仍可产生输入相关权重；块管理并非仅边界做一次attention。
- KDA有界门仅限制特定逆缩放，SiTU仅限制中间坐标；视觉、因果mask、递推均使“全模型无顺序”说法不成立。
- 2.5倍/独立AttnRes1.25倍/单kernel283.6→114.4ms各自有不同对象和条件，不相乘、不冒充本项目测速。
- 参考MoE训练NotImplemented、Flash要求、生产缓存未公开；没有把selected11文件开放等同完整训练可复现。

静态通过3页frontmatter ID/order、已存在先修ID与实际路径、正文相对链接、18组details答案，以及134个KaTeX表达式。额外扫描`operatorname{}`等缺反斜杠但可能正常解析的错误。该检查不是浏览器视觉验收。

冻结前验证旧K2研究、Linear教学包、K2教学包共166路径SHA及大小均未变。root的三份笔记当前SHA已记录，用于定位本包采用的依据。余项由root接手：独立全文/公式复核、docs集成、共享catalog/build、移动端公式/导航/搜索与浏览器检查。
