# 2408.03314v1 原文研究交接

状态：本次有界原文研究完成；可为1110和论文带读供稿。不是章节成稿、模型复现或全书验收。未操作Git、docs/labs、未改原获取manifest/已冻结1104包。

## 实际完成

- 原文固定v1，37物理页。全页TXT+PNG实际阅读，覆盖主文、文献、附录A—M、图1—29；没有编号数据表。页36/37新渲染200dpi后核完整小字输出。五份阶段台账依次落盘，不将获取或哈希视为阅读。
- 原缓存76文件（HTML/PDF/37TXT/37PNG）均与原manifest逐项SHA/size相同。PDF SHA `ded7b20b51493258c5ce2a1a024cd33dd752de1fa3373d1207620da4cfe24545`。
- 官方代码仅定位链接：作者主页该论文条目无code入口；附录G的评分项目为OpenAI PRM800k；HF Search and Learn是后续开放模型项目，不冒认本论文原实现。不读/运行上游源码，不下载模型/数据。
- 写出中文主笔记、图证据索引、成本代数手推和有限原创手算。无模型训练/推理、采样、准确率复算或预算扫描。代码仅哈希与冻结检查。

## 最应带入课程的限定

1. compute-optimal是给定题目、预算下的理想策略目标；论文实际为有限候选、按五组难度的近似选择，测试题各bin两折互选互测，不是理论全局最优。
2. 每题2048生成估难：oracle用标准答案，predicted用PRM均分；两种都在研究中出现，估难成本明确未计主要曲线。图9约14倍模型比较用oracle难度，不能称预测难度的端到端部署实测。
3. PRM是MC软return标签；revision选解另训ORM。链内/跨链ORM两级聚合与majority全候选一次投票不同。
4. 生成预算近似与6PDtr/2PDinf生命周期式不等于完整硬件/现金/延迟成本账。a=M+3(M−1)/R的R是总使用期推理token与预训练token之比，不是每题长度或并发。
5. 保留负结果：大预算beam在easy组退化、最难组收益少、revision可能把正确改错、ReSTEM式再训削弱多轮修改。多数机制解释为作者假说，非被独立隔离证明。
6. 模型参数绝对量/完整训练steps、精确revision选模点、seed、全成本账等保持未知。被选输出中终答正确和每一步严密也要区分。

## 文件与校验

- `research/reading/testtime-scaling-stage-1.md` 至 `stage-5.md`：真实逐页台账。
- `research/reading/testtime-scaling-notes.md`：完整研究笔记与1110教学连接。
- `research/reading/testtime-scaling-code-entries.md`：有限网页入口阅读范围。
- `research/reading/testtime-scaling-source-check-results.json`：实际缓存身份核对结果。
- `research/testtime-scaling-source-check.py`：只读原获取manifest、校76缓存。
- `research/testtime-scaling-freeze.py` / `research/reading/testtime-scaling-freeze.json`：11产物+79来源的SHA/size冻结，无自哈希循环。
- 新辅助缓存仅 `.references/testtime-primary/testtime-scaling-v1/detail-36.png` / `detail-37.png`；不提交上游资料。

在仓库根运行 `.venv/Scripts/python.exe -B -X utf8 research/testtime-scaling-freeze.py --verify`。验证器按自身文件位置找根，可从别处调用；未声称做过额外foreign-cwd行为实验。

## 执行边界与未完成

fitz渲染首次因虚拟环境无该模块失败，无文件写入；随后现成pdftoppm成功。一次Windows通配rg路径失败；一次官方仓库目录网页点击Internal Error。没有循环重试，没有安装依赖，没有隐藏模型执行失败。阅读图表不产生新的实验成绩。

本研究没有复现PaLM2训练/搜索，没有固定第三方工程repo commit，没有全面审计评分器，没有阅读全文引用论文或未来版本。原论文复现实验和低成本难度预测若成为后续课程任务，需另立资料与条件；本次不扩大范围。
