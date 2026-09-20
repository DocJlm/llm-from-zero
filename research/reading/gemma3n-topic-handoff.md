# Gemma 3n 三稿与 Lab38 冻结交接

2026-09-20。只改gemma3n-topic指定研究/草稿、Lab38及独占新论文缓存。未改docs、共享构建、旧Gemma3n研究、Gemma历史冻结稿或K3冻结稿，未发布。

## 三稿

| 草稿 | 拟集成路径 | ID / order |
|---|---|---|
| gemma3n-topic-drafts/model.md | docs/zh-cn/models/gemma-3n.md | model-gemma-3n / 114 |
| gemma3n-topic-drafts/paper.md | docs/zh-cn/papers/gemma-3n.md | paper-gemma-3n / 118 |
| gemma3n-topic-drafts/lab.md | docs/zh-cn/labs/gemma-3n.md | lab-gemma-3n / 116 |

各6道details详解，共18道；互链和已存在先修核过。带读题名明确“官方资料与机制带读”，没有伪造独立Gemma3n报告。模型页从E2总数与有效数进入，再讲切片、PLE、AltUp/LAuReL、共享KV和模态/模板；训练未公开细节保留未知。原论文版本与Gemma3n代码改法分开。

## 新完成真实阅读

- MatFormer 2310.07707v2，30页全文/附录/参考文献/checklist；全部图1–11、表1–14实际看图。
- AltUp 2301.13310v2，19页全文/补充A–G/参考文献；全部图1–6、表1–8、算法1/2实际看图。
- LAuReL 2411.07501v4，11页全部正文/参考文献，无单独附录；图1–3、表1–7实际看图。
- 原文PDF/逐页txt/png在 `.references/google-primary/gemma3n-topic/`；SHA、固定版本与下载状态在acquisition。获取记录不反向改成已读，真实已读范围另见source-records与mechanism-primary。
- Gemma3n官方概览/博客/模型卡正文重读，3图实际重看；固定HF文本机制类与TextConfig范围、E2/E4元数据模板部分读取、切片表前4行回核，详见code-review与15条source-records。未冒记完整HF模型或USM全文。

关键研究补充：MatFormer v2每步只抽一个宽度；家族4X预算非单XL预算；AltUp原式用旧active而Gemma用predicted active；LAuReL原文AB/BA次序与百分比有疑点，课程采用自洽U/V形状并复算；Gemma额外RMS使其非线性。原文图表疑点保留研究笔记，没有以勘误清单组织读者正文。

## Lab38 与实际验证

`labs/38-gemma3n/{mechanisms.py,run_lab.py,checks.py,README.md,sources.json}`；真实结果 `results/reference.json`；实际复验、异cwd和拒覆盖记录 `validation/`。

代码是原创CPU float64小张量，K2/D2或3/r1，norm gains固定1、活动路0；无模型权重、无API、无音图编码器、无完整Transformer训练。分别做FFN前缀、PLE lookup/入口投影/当层门控、经典AltUp与Gemma式输入相关AltUp、低秩/归一化/初始化梯度、共享KV读出和storage核对。昂贵函数调用次数实际计数。

27项测试通过；独立标量/循环oracle、手算答案、两项finite-difference gradcheck、非法形状/词符与因果可见性检查。首次一个随意的差异幅度断言0.5过大（实际0.463956），已改为0.1表示显著不相同，记在code-review；算子未为迎合预期改输出。

实际结果：前缀与mask误差0；完整与小FFN输出差0.0681268；未选gate梯度0；同token不同hidden的PLE增量差2.062233；经典AltUp输出[[2.25,2.75],[1.75,3.5]]；低秩两乘/显式VU误差5.55e-17；只up零时up梯度范数2.659417、down0，两因子全零均0；Gemma式归一化支路非可加差1.511767。

KV给定B1/T32768/W512/Hkv2/d256/双字节，K+V共享逻辑272MiB=0.265625GiB，对照全35独立476MiB；明确非峰值/非W-1后端实测。view可见64字节但底层256，clone64。尾窗口只够末query，整段prefill使用会拒绝无可见键情况。

从异cwd执行输出与reference完整一致；对已存在输出实际返回非零且SHA未变。204处KaTeX严格解析、18details、前置页和正文内部链接检查通过。现有Gemma3n/Gemma历史/K3共90冻结路径SHA未变。

## 复验命令

在仓库根目录：

```text
.venv/Scripts/python.exe -X utf8 labs/38-gemma3n/checks.py
.venv/Scripts/python.exe -X utf8 labs/38-gemma3n/run_lab.py --output labs/38-gemma3n/results/root-review.json
.venv/Scripts/python.exe -X utf8 research/reading/gemma3n-topic-verify.py
node research/reading/gemma3n-topic-static-check.mjs
```

第2条需新文件名；其余默认只输出检查结果，不改研究冻结记录。`--record-checks`只用于初次建立记录，已有记录会拒绝覆盖。正常实验不依赖.references；SHA来源核对脚本需要私有缓存还在。

## 未完和边界

root负责全稿独立审读、集成docs、共享构建和浏览器移动端/公式验收。作者只做三稿静态检查，没有宣称网站验收完成。

USM全文、完整音频底层类/timm视觉实现、发布受限config/tokenizer、原Notebook总数与API的537395136差额（其中64余差）仍未解决；不把总数强行拆到各模态参数。原文匿名模型不是3n；有效参数不是总存储；手机性能/全部预训练后训练未复现。先前Datawhale剩余清单任务保留，未被本轮取消。

冻结清单：`gemma3n-topic-freeze.json`（排除自身，包含本交接、全部Lab产物和新缓存哈希），请集成时只复制三稿，不改作者冻结包。
