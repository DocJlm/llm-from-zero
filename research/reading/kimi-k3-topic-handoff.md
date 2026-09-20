# Kimi K3三稿与Lab35冻结交接

2026-09-20。作者完成该有界教学包，交接后保持冻结。只写指定新路径；未改docs、共享构建、旧研究、参考缓存或发布。

## 文件与接口

| 草稿 | 目标正式位置 | ID/order |
|---|---|---|
| `research/reading/kimi-k3-drafts/model.md` | `docs/zh-cn/models/kimi-k3.md` | `model-kimi-k3` / 112 |
| `research/reading/kimi-k3-drafts/paper.md` | `docs/zh-cn/papers/kimi-k3.md` | `paper-kimi-k3` / 114 |
| `research/reading/kimi-k3-drafts/lab.md` | `docs/zh-cn/labs/kimi-k3.md` | `lab-kimi-k3` / 114 |

每页6题，18题全部details折叠解答。正文按“序列记忆—深度来源—专家容量—训练与服务”连接；三页互链，引用已存在K2/Linear与主线基础。独立Attention Residuals完整带读仍留作后续，不声称本包完成该单元。

`labs/35-kimi-k3/`包括原创核心/运行/检查三文件、README、requirements、sources和实际JSON结果。核心数据明确给出，不下载权重、不导入上游模型、不用GPU/API。默认打印，`--out`拒覆盖。

## 重点与边界

MLA两种路径不只对比结果：标量oracle逐个形成K/V和softmax，首token手算，未来扰动、各输入与投影梯度、逐前缀重算和置换条件都有针对性检查。共享支路在NoPE下保留，输出gate位置一致。未实现完整输入/输出投影、量化或生产缓存。

AttnRes按`[S,T,D]`的S轴选择同token深度来源，key归一化/value原值；固定查询随输入产生不同权重。块trace使用明确常量子层输出，处理空partial/embedding/尾块；online-softmax含极端logit验证。K3按12完整decoder层计块与独立论文按子层计数分别解释。

KDA旧门与有界门的不同、16步log逆缩放、递推顺序、SiTU局部界及后续线性放大有实际算术。MLA条件BF16/B1/1M展开1440GiB与压缩27GiB；单份KDA状态若另设float32则414MiB。未将它们写成整模型实际显存或推荐硬件。

模型/论文另覆盖2.78T/104.2B、69KDA24MLA、LatentMoE/QB、per-head Muon、数据重述/原生视觉/渐进上下文、SFT/9教师RL/MOPD、QAT、MTP→draft、Agent环境、系统状态与评测口径。MOPD明确学生on-policy采样；report1层MTP与config0、训练NotImplemented及参考展开缓存都保留。

## 复验

```text
.venv/Scripts/python.exe labs/35-kimi-k3/check_examples.py
.venv/Scripts/python.exe labs/35-kimi-k3/run_lab.py
node research/reading/kimi-k3-topic-validate.mjs
.venv/Scripts/python.exe research/reading/kimi-k3-topic-verify.py
```

第一条实际24项unittest通过；保存原始输出时使用`-X utf8`，记录在`validation/checks.json`。实际CLI输出目录拒覆盖、已有report SHA不变。默认运行数字在`validation/default/report.json`。静态脚本更新本包的静态JSON；verify默认只读。冻结文件若只做哈希验证，请直接按manifest逐条比较。

已通过：134个KaTeX片段及缺反斜杠词法检查、3页ID/order、已存在先修实际路径、目标链接、18题折叠结构。4个直接来源与11个HF文件SHA核对；原K2/Linear共166冻结路径不变。

实际MLA最大分数差1.665334537e-16、输出差1.110223025e-16，前缀重算差0；AttnRes在线合并差1.110223025e-16。小算术保持float64，报告不声称BF16内核/GPU性能或K3能力测量。

## 研究与SHA

沿用root三份完整阅读笔记，个人本批又读K3页4—7/10—15全文提取文字、AttnRes页3—5文字、HF配置全文及文本实现304—665/877—1089行。没有冒称本作者重读所有47/21页图像与全部11HF文件。完整范围与来源原SHA见`sources.json`、`kimi-k3-topic-validation.md`。

| 核心代码 | SHA256 |
|---|---|
| `k3_arithmetic.py` | `9e2abc98ffc98d7b9cf4483d5f67c2db134bcad07981cd0e4aa18058700694ca` |
| `run_lab.py` | `c3d87ddd5de911bbeb02b4a64e045a56c4128f5bec02f6d472a297bf55a39ab0` |
| `check_examples.py` | `91e7c7c1ac395ed206a808c595a706ad9d297a9994895b473ed37f866c80a5af` |

本包全部文件SHA/字节数在`research/reading/kimi-k3-topic-freeze.json`；清单自身SHA及交接SHA在最终消息提供。代码与正文冻结，不私自修改根代理集成副本。

root后续完成独立全文/公式审校、docs集成、catalog/build、浏览器与手机阅读检查。静态解析不代替视觉验收；总goal与既有Datawhale余项继续，不在此处标整书完成。
