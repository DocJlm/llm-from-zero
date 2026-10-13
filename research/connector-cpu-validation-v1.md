# 1604 / Lab100：原创CPU机制检查

2026-10-13，从`2eb835d0`继续。Lab100位于[labs/100-visual-language-connectors](../labs/100-visual-language-connectors/README.md)。本批完成输入冻结、独立参考、NumPy运行、CPU自动微分与证据核查，未完成真实模型协议或正式1604正文。

## 实际执行与证据

| 阶段 | 实际结果 | 证据 |
|---|---|---|
| 原创输入 | 9条route、38个有效算例、28个预期拒绝，共66个fixture；处理器尚不存在时生成 | `23a9de`；`build-connector-inputs-v1.py`、cases/schema/input-origin |
| 独立参考 | Decimal80位，105项闭式、关系、中心有限差分检查通过 | `62ab67`；[reference checks](./connector-reference-checks-v1.json) |
| 冻结 | 78文件，发生在pipeline.py/run.py创建之前 | `f11202`；[input-freeze](../labs/100-visual-language-connectors/input-freeze.json)，15086B，SHA `d0cd97b8a2441f2d264639f0437b906a8f3914743ce1756b030c9dae00f1a7fe` |
| NumPy首次完整运行 | 38正常完成、28按约定拒绝、0意外异常；2403比较字段，其中718数值；14项跨算例检查 | `bfd557`；[完整报告](../labs/100-visual-language-connectors/results/development-v1/report.json) |
| 子集运行 | 只执行R05，报告full_matrix=false；不冒充66例通过 | `c924b8`；[子集报告](../labs/100-visual-language-connectors/results/subset-v1/report.json) |
| 实际CPU自动微分 | 15份输入、114项检查通过；两份chain各执行4种模式 | `714207`→句柄41418→`82f952` exit0；[autograd报告](../labs/100-visual-language-connectors/results/autograd-v1/report.json) |
| CLI保护/文件核查 | 已有输出、未知case、越界输出、重复case均exit2；旧结果文件逐一核SHA保持不变 | `96bc7f`；[CPU接收](./connector-cpu-acceptance-v1.json) |

运行环境实际为Python3.13.7、NumPy2.3.5、PyTorch2.9.1+cpu、CPU float64。Torch探测`39b89c`先返回活跃句柄74017，沿原句柄轮询`863bec`正常exit0；未因等待重启。两句柄均已结束。NumPy与Decimal参考的最大绝对数值差为`3.552713678800501e-15`（`9c51c4`），在预先声明的atol1e-10/rtol1e-9内，没有看到误差后放宽阈值。

接收文件5573B，SHA `4594b85018107f4a55705bcf9befbcc17dcc60bef4394e0dbee80f12a0476054`。它核78冻结文件、完整/子集/autograd三组manifest各149/84/96文件身份、源码身份、完整输入覆盖和全部自动微分比较。计算器不读取case_id或参考，运行器在所有实际计算结束后才解析expectations；实际代码和输入保存在每组结果中。

## 本批解决的具体教学问题

投影用方阵、非方阵和纯bias三个输入，防止把同宽或同形误当作已语义对齐。chain数学导数独立于requires_grad标志：冻结下游权重时前面w仍能反传；只调用eval时下游权重仍可获得梯度和更新；detach与no_grad两种负对照的实际backward异常、grad=None和没有执行optimizer step均保留。x=0的对照区分真正的0梯度和根本没有梯度。

Q-Former三种mask用同一组符号值及只改变最后文字的反事实输入，核query隔离、文字因果和双向路径。它是QK为零时的均匀读取算例，没有实现完整Q-Former。Resampler同时检查latent是否进入K/V、query数/视觉位置数改变、无位置条件下的排列和大logit稳定性；实际autograd还将query作为Q及K/V的一部分，与独立Decimal中心差分核对，而不错误detach掉latent的K/V路径。

标量双门分别记录参数、门值、梯度和一次无momentum/weight-decay的SGD。零cross门可使其分支参数当前梯度为0而门梯度非0；分支值为0或误差为0时门也可能不更新。两个门不能合成一个参数；这里标量FFW与真实高维网络明确分开。

多图用单独的图像事件与文字位置，记录最近前图/下一图索引、无图零分支和因果文字历史。改变旧A时，当前B的直接输入不变，但历史平均可以改变。这证明所构造信息图允许间接传值，不证明真实模型保留全部旧图细节。

decoder-only在连续视觉前缀加入后，监督位置移动而目标数和loss不变；encoder-decoder则在输入上右移一次，logits按同位置预测labels。两者实际CPU交叉熵梯度都与独立参考一致。右padding、全忽略目标、首位置目标、重复符号ID和非法词表ID均有拒绝结果。符号token不是汉字分词结果，也不是原始LLaVA脚本精确tokenizer掩码。

全局loss按有效目标总数归约，空rank和不等计数都有算例；本批只核归约算术，没有运行DDP或多GPU通信。总可训练参数量不能代替权重/激活/KV/优化器的完整资源预算，后续协议继续分别处理。

## 限制与下一步

`8de1e4`尝试用现有运行时的jsonschema引擎核schema，实际返回ModuleNotFoundError；没有安装依赖或声称引擎验证通过。schema的route/required结构已核，Python处理器的全部声明拒绝路线已实际执行。schema跨字段限制以CONTRACT为准，该限制写入冻结与接收记录。

没有执行上游代码、下载权重、调用真实tokenizer/processor/模型API或GPU；CPU线性层和小张量不是预训练VLM。正文、交互、真实模型质量、实际分布式验证都不能由这些绿色检查推断完成。没有新增Datawhale全文阅读记录。上游来源仍只用此前真实阅读范围，没有把fixture生成计作读论文。

下一批先固定实际采用的开放checkpoint及processor/tokenizer/源码修订，完成CPU至单GPU/多GPU实验协议；只下载必需小型配置/代码资料，不默认下载大权重或收费执行。补原始LLaVA与采用后续连接器的准确差异，再写1604完整解释/推导/练习和原创交互，接入并检查网站。已通过的CPU检查不反复重跑，除非新修改或新问题需要复验。网站仍228内容+7导航，本批没有构建或冒称新增正式章节。
