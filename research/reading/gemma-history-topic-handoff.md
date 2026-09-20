# Gemma 1/1.1→2→3：五稿与Lab36冻结交接

2026-09-20，read_language_training。五稿已完成自审、局部公式/链接/元数据检查与CPU实验。只修改获配的`research/reading/gemma-history-topic-*`、`gemma-history-drafts/**`、`labs/36-gemma-history/**`。未修改原研究、源缓存、K3冻结文件、docs或共享构建，未发布。

## 交付与集成映射

| 草稿 | 拟入路径 | ID / order |
|---|---|---|
| `gemma-history-drafts/model.md` | `docs/zh-cn/models/gemma-history.md` | model-gemma-history / 113 |
| `gemma-history-drafts/paper-gemma-1.md` | `docs/zh-cn/papers/gemma-1.md` | paper-gemma-1 / 115 |
| `gemma-history-drafts/paper-gemma-2.md` | `docs/zh-cn/papers/gemma-2.md` | paper-gemma-2 / 116 |
| `gemma-history-drafts/paper-gemma-3.md` | `docs/zh-cn/papers/gemma-3.md` | paper-gemma-3 / 117 |
| `gemma-history-drafts/lab.md` | `docs/zh-cn/labs/gemma-history.md` | lab-gemma-history / 115 |

五篇合计30道details解答，237处KaTeX公式检查通过；所有已引用先修ID及实际路径已核，虚拟内部链接限本包五页。没有链接未完成的Gemma3n/4条目。五篇正文约70KB，模型专题从学习助手需求进入，报告页分别讲参数/训练/版本证据、教师分布与消融、长文/视觉/目标压缩。

## 核心解释与保留的未知

- 第一代2B MQA、7B MHA及7B残差3072/拼头4096；GeGLU每路16384/24576与报告两路合计；报告与代码词表差128行只做计数对齐，不猜token用途。
- v4正文1.1 IT与附录1.0分开；61.2%含平局半分、固定对手/样本；1.0区间覆盖50不等于等效性证明。SFT和Bradley–Terry奖励模型明确，未公开策略算法不填PPO/DPO。
- Gemma2的2/9B教师CE与27B原文监督分开；推导CE=教师熵+forward KL、q−p，硬采样梯度仅在固定上下文的期望中一致。消融固定2B/500B/7B，不等同最终9B训练。
- GQA每KV对应两Q，softcap在mask前、支路postnorm在残差相加前；27B分数标度144不同头宽128。补全2/9/27B层宽/每路FFN表。
- Gemma3五局一全、1B32K/512、其他128K/1024、QKnorm在RoPE前、全局基数1M与因子8；图7PPL<1、图例比例和P&S表PT/IT矛盾保留。
- 全部ViT4096patch后才空间4×4池化到256，417M外投影另算；P&S原图加最多四裁剪；图像已知块内双向与目标文本因果分开。
- 教师候选256按概率采样，不等于top-k；原创Lab只显式选{0,2}并重归一化，未补有/无放回假设。QAT约5000步与PTQ区分，后训练方法名不扩成精确配方。
- 34层4B的局部紧凑缓存只是实现条件；固定历史代码全层全长分配，默认8192不是报告128K。计数包含batch/元素字节/头/层/窗口，不写成显存实测。

## 原创Lab36与真实结果

`labs/36-gemma-history/`包含核心函数、运行器、28项检查、README、requirements、固定来源与结果。

- Q4/KV2/T4/D4，GQA与Python标量循环在全局、局部、QKnorm+插值、query scale覆盖四种条件下，最大差都为4.44e-16。
- RoPE范数/相对位置/插值、未来位置干预、KV重复等价、窗口包含自身；错误mask→softcap的未来质量0.2887654058，正确顺序为0。
- RMS与支路归一化、GeGLU标量公式与18参数；支路正确结果(3.8485277,5.1313703)，和后norm错误例约(0.8485281,1.1313708)。
- 教师CE1.4487519045、熵1.1097385521、KL0.3390133524，一次学习率0.4的真实logit更新后CE1.3829896822。自动梯度对独立中央有限差分最大差1.56e-11。
- 8×8二维池化与坐标求和一致，首通道输出13.5/17.5/45.5/49.5；错误摊平分组7.5/23.5/39.5/55.5。
- batch1/KV两字节/128K条件，全长17GiB，真正局部紧凑为2.61328125GiB；8192档亦保存。没有分配这些大缓存。
- 实际拒绝覆盖已存在结果目录，原JSON SHA不变。依赖实际Python3.12.10、Torch2.8.0+cpu、CPU float64，未联网下载权重或调用API。

## 复验命令（仓库根目录）

```powershell
.venv/Scripts/python.exe -X utf8 labs/36-gemma-history/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/36-gemma-history/run_lab.py --out runs/gemma36-root-review
node research/reading/gemma-history-topic-validate.mjs
.venv/Scripts/python.exe -X utf8 research/reading/gemma-history-topic-verify.py
```

第二条目录需未存在，也可以省略`--out`只打印；维护脚本`--record-checks`仅用于首次记录，已存在日志时会拒绝覆盖。普通verify只读，并核当前冻结清单（存在时）、静态记录、实验代码/输出、13份源SHA、旧冻结184路径未变。

## 研究诚信与未完成范围

`gemma-history-topic-reading.md`、`gemma-history-topic-source-records.jsonl`记录本批实际原文范围。复用root三份报告全文、7JAX和10历史PyTorch研究；本人本批回读G1页2/3/4/5/17，G2页2/3/5，G3页2/3/4/7/8；实看G2图页5、G3图页7；配置全文及指定源码段。没有把复用笔记算成我再次通读全部原文。

没有执行完整模型、分词器、图像裁剪、低精度kernel、全模型训练或作者基准。没有测量GPU速度/内存，没有将算术更新称为能力提升。站点全文整合、构建、搜索、导航、移动端与浏览器验收待root进行；本组先保持冻结，等新路径分配后再开始Gemma3n。

`gemma-history-topic-freeze.json`记录全部交付SHA；清单自身SHA在最终交接消息提供，避免自引用。
