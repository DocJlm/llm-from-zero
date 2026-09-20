# Gemma 4 三稿与 Lab 40 交接

2026-09-20。本批完成并冻结，等待根代理全文/代码独立复核与网站集成。Gemma 3n 和历史作者冻结包未改；没有修改 docs、共享构建、部署或环境。

## 可集成稿件

| 作者文件 | 正式目标 | ID / order |
|---|---|---|
| gemma4-topic-drafts/model.md | docs/zh-cn/models/gemma-4.md | model-gemma-4 / 115 |
| gemma4-topic-drafts/paper.md | docs/zh-cn/papers/gemma-4.md | paper-gemma-4 / 119 |
| gemma4-topic-drafts/lab.md | docs/zh-cn/labs/gemma-4.md | lab-gemma-4 / 117 |

每页6道details解答，共18道。模型稿18447 bytes，论文稿18419 bytes，实验稿16949 bytes；准确SHA见静态检查记录与freeze。正文从图文语音请求进入，不以勘误列表作为主线。

覆盖PLE查表/输入投影/当前层门控、有效与总参数；12B原始像素与波形输入，对照ViT表示池化和Mel/Conformer；共同原始投影后不同K/V、部分RoPE坐标/频率、条件37.5%；跨层共享和实际JAX完整缓存；26B routed/shared FFN与router/dense/ragged执行区别；训练、thinking、QAT、MTP与各项评测条件。

## 真实原文范围

gemma4-topic-primary.md保存本次逐页/方法笔记，gemma4-topic-source-records.jsonl有29条带SHA来源记录，区分全文、部分和重复。

- 报告2607.02770v2：17页文字完整阅读；PNG物理页2、3、4、5、6、7、8、16、17覆盖全部Table1—12、Figure1—2与Algorithm1。书目不是引用论文全文，贡献者名单不计教学成果。
- 模型卡、release正文、5份config、5份generation全文；E2/12模板全文，首次截断E2已补齐；另3份模板按SHA做重复映射。
- 固定JAX核心modules/config/moe/model入口/layers与位置函数全文；transformer仅笔记中记录区间。
- Unified image processor全文；audio extractor完整类主体；两个embedder、有效媒体替换及processor选定区间。没有重读完整decoder、框架、所有媒体encoder或被引机制论文。
- 根代理原证据代码只读，不运行其会覆盖旧结果的主程序；原65/26检查不计Lab40。

报告SHA：b20b25f18d76217d0c49c89f9ed1ffe3cf1912cd8ce710e1a325977653c7bfa6。

JAX：0513283af5afffa27390b6ede2facc35d0f16e08。Unified HF：c587bc884db2c2e31fc2b8102314656b17aa07b1。五个IT仓库revision逐个保留于台账和论文正文。

## Lab 40 实际结果

Python3.12.10、PyTorch2.8.0+cpu，float64小张量。原创坐标像素、数列和矩阵，没有权重下载、API、GPU或训练。

- 像素3×12×12→4×108，独立像素索引oracle误差0。同均值异排列，空间敏感投影差1890。缩小输入链oracle误差2.08e−16；padding输出L1为0.36616，按有效坐标筛选后剔除。
- 音频641和17点→[2,2,640]，mask为[[true,true],[true,false]]。最后部分帧保留，标量投影oracle误差1.28e−16；空输入、采样率和梯度有针对性检查。
- KV为5×16，旋转0/1/8/9；独立16×16旋转矩阵与标量注意力核对。输出差2.22e−16、raw梯度差7.11e−15；错误最终K=V的反例输出差1.26681。
- 原K+V1280 bytes、紧凑800；V view逻辑640、底层800；返回完整K后指定两份payload同时1440。不是进程峰值，scatter/autograd/注意力矩阵仍需另计。
- 五型号KV为batch1、32768位置、每元素2 bytes的条件公式，GiB除2^30；并列全长、窗口/共享、紧凑全局三种假设。参数账无大张量分配，FFN账不含router等其它模块。

原创实现不导入上游Gemma；原始码版本与生产fp32/bf16计算边界清楚。oracles.py为独立慢速表达，非同算法副本。

## 实际检查与复验

- 28项行为/边界/反例/梯度检查通过。
- Lab正文3个Python块实际单独执行，输出保存于validation/checks.json。
- 从仓库父目录用绝对脚本路径运行，完整JSON与observed相同。
- 覆盖已有结果返回2，原结果SHA不变。
- 三稿137处KaTeX严格解析、18折叠答案、站内路径存在性通过。未运行共享catalog/build/browser。
- Gemma3n与Gemma历史作者冻结45个文件SHA保持不变。

在仓库根目录复验：

```powershell
.venv/Scripts/python.exe -X utf8 labs/40-gemma4/checks.py
.venv/Scripts/python.exe -X utf8 labs/40-gemma4/run_lab.py --output labs/40-gemma4/results/root-review.json
.venv/Scripts/python.exe -X utf8 research/reading/gemma4-topic-verify.py
node research/reading/gemma4-topic-static-check.mjs
```

运行输出请使用不存在的文件名；verify默认只读，不加已执行过的 --record-checks。静态和来源记录生成器遇到已存在记录只比较，不覆盖。

代码SHA：

- mechanisms.py：77f21a3345abb5faf56b9586ef0b0f8ef632c2e9a11466d2913f918dcbecd579
- oracles.py：25c61d0ffe7a51e921b792e9fb1fbf0b95a463f13ac48a0f189896d534a33f1b
- checks.py：087081a1f50bd5f0300829c7fdc1f3f91a9583807692523d4c20d41068a60572
- run_lab.py：ef0f75f952f0a5000db2d731f9916ac2503eb48bf044a2d31309edbd5a70f136

## 自审与未完边界

已检查三稿计算链、来源和解答；自审统一二维旋转分量为a/c，避免与频率基数混淆；12B资源公式分行，明确先算bytes再换GiB；解释payload含义。有效参数不等于常驻内存，共同原始投影不等于最终K/V，原始拼接不等于表示池化，37.5%不等于整模型降幅。

完整训练/后训练/QAT配方仍缺公开条件；Table3的Gb标注、35M模块边界、模型卡与报告音频均值差异不补成确定答案。安全描述缺数值分母，不编造指标。

根代理后续：三稿/Lab独立复核、docs集成、浏览器和移动端验收。原Datawhale余项未取消；本批完成不表示Gemma全家族或整书完成，未发布。
