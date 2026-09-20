# 907/908 与 Lab49 冻结交接

2026-09-20。以下为作者已完成范围，root独立审读和网站验收待进行。先前研究包 `moe-mtp-research-freeze.json` 保持不变，不把后续制作混入69页论文阅读记录。

## 两份完整草稿

- `research/reading/moe-mtp-drafts/mixture-of-experts.md` → `docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md`。ID `course-mixture-of-experts`，order907。完整讲门权/路由/派发回收/Top1梯度/容量/分组辅助项/参数账，6题折叠解答，另1个辅助项反例深入框。
- `research/reading/moe-mtp-drafts/multi-token-prediction.md` → `docs/zh-cn/course/09-modern-architectures/multi-token-prediction.md`。ID `course-multi-token-prediction`，order908。完整讲目标偏移、文档/padding、两种结构、各偏移分母/微批量、共享输出梯度、教师未来依赖与推理边界，6题折叠解答。

两稿互链与先修已作目标路径检查；未写docs、未改catalog/config/index、未运行全站build。

## Lab与正式结果

`labs/49-moe-mtp/`：config、requirements、README、common/moe/mtp/scalar_oracle/run/check_examples/verify_saved七个Python文件；正式输出 `runs/cpu-fixed-v1/report.json`。

配置SHA `2316334b794cb4d85c1ff79e943544d9f57b094c8da18db56db5fec6dc9b78cc`。

report SHA `3251bfa9d77c6479254e8dba26c10ac7c2ce09cca163f01fa8f259377518101d`。

程序只有CPU真实机制计算，没有训练、optimizer更新、GPU计时、下载权重或网络API。MoE112参数、并列MTP544、顺序MTP504。所有输入固定于运行之前；MTP count `[7,4,1]`、总12。生成正式结果后未修改源码/config/正式report。

`report.json` 保存各结构完整初值、logits、loss sums/counts、全部参数梯度、逐head/逐文档/微批量等对照梯度、错误对照差异及完整输入Jacobian禁路径检查摘要。`verify_saved.py`独立按文档/专家做标准库标量前向并差分全部参数，不导入Torch。

## 实际通过的命令

```powershell
.venv/Scripts/python.exe -X utf8 labs/49-moe-mtp/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/49-moe-mtp/run.py --output labs/49-moe-mtp/runs/cpu-fixed-v1
.venv/Scripts/python.exe -X utf8 labs/49-moe-mtp/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/moe-mtp-validate-drafts.py
node research/moe-mtp-validate-math.mjs
```

其中正式输出目录已存在，**不要重跑上面的保存命令到同一个目录**；它应拒覆盖。复算用不带`--output`的run或另选新目录。CLI的异cwd/默认不写文件/拒覆盖已经由32检查实际运行。

32行为检查通过；4正文Python块通过；197条数学KaTeX strict通过。标准库全坐标差分：MoE四配置544坐标最大3.13e-11，并列544参数最大4.64e-11，顺序504参数最大3.93e-11。实际禁止Jacobian条目分别22464和22848，共**45312**，最大绝对值0。顺序结构允许教师未来路径非零，其他未来/跨文档禁路径为零。

逐head顺序反传对共享unembedding也核对。错误微批量平均产生约.0559/.0594梯度差，错误清空共享输出梯度产生约.0989差；没有用loss数值排名两个未训练的不同结构。

作者对12题解答的推导和算数手工核验、初次验证器/KaTeX错误及修正、全部检查范围在 `research/reading/moe-mtp-lab-author-review.md`。自动统计details/题目数量不代表语义正确证明。

## 未完成/不声称的范围

- root独立整篇/程序审校、全站build和浏览器验收尚待进行，不能提前记入已验收正文。
- 官方MTP gated源码、完整推测解码/缓存、多卡通信/真实训练/硬件吞吐未做；CPU数学实验不替代这些证据。
- 研究来源完整阅读者身份保持原台账，本文不重记全文次数。作者未改任何原冻结包、共享依赖或公共站点。

本批文件SHA清单为 `research/reading/moe-mtp-lab-freeze.json`，不包含`__pycache__`或root后续验收文件。冻结后作者暂停这批路径，root接管整合；不自行commit/push。
