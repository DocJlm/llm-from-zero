# 1108 完整候选交接

2026-09-20，作者。候选完成，交root作正式docs接入、最终编辑与网站验收；本次没有改docs或操作Git。

- id `course-small-reward-training`，order1108，第十一编；建议URL `/zh-cn/course/11-reinforcement/small-reward-training`。
- 候选 `research/reading/rl-training-course-1108.md`，40437字节、681行；最终SHA `5bcfa20f94e439776e6a18009609ef95a3504467d8ebb018ce40a77fa9a227cf`。
- 13节、六道完整详解；从原创短算式、SFT标签、真实采样和评分，走到old/ref/固定优势、参数更新、验证、半轮恢复、唯一测试与CPU/GPU边界。不是提纲或占位页。

## 真实实验与正文的对应

数值原包唯一全产物清单仍为 `research/reading/rl-training-course-numerical-handoff.json`（SHA `af0b9295852039a8d6a6631217fcda87db016dec195caa2b5f9c10f4bd1881fa`）；其41产物在本次章节静态核查中逐项身份一致，没有改字节。root已告知该包私有push `1537cbec24d557d126504784a15b2a3ab5cfcd73`。这里不重建数值清单或复制结果。

实际主90 SFT+24 RL，恢复15 RL，总129次backward/optimizer，0失败/0追加训练；主192份384token、恢复112份224token，总304份608token；另162份贪心评测。12组作者检查与一次`--verify-only`完成。新进程step10、下一批6、final24逻辑状态逐tensor相等。

正文保留不改善结果：验证算式四时点均6/16，NLL从0.668708升至0.715190，选中第0批；去重测试只测同一模型一次，算式6/16、未练数字复制0/2。训练复制起点本来2/6且之后不变，不能称新遗忘。29/48混合奖励组、116非零优势回答、24次actor变化；首步新Adam和零reference KL，支持本次观察到奖励项作用。首步正文policy loss `1.16e-17` 来自真实Torch归约 `1.1564823173178714e-17`；独立标准库重聚合 `1.5034270125132327e-17` 是另一浮点归约，均按1e-12原门槛核对，不互换日志。裁剪严格活跃比例全0已明说，未把本次结果当成平台生效证据。

## 作者检查范围

1. 完整原创写作与逐节复核；原先长输出中的第8节被截断后已单独读取280–430行，未把截断输出当全文。公式显示分隔在静态运行前统一为本站`$$`。另三处编辑收窄了mask示例对应、正优势为目标鼓励而非概率必增、shift输入包含范围。
2. `rl-training-course-math-check.mjs`：60公式（含14显示块）严格KaTeX通过，实际Markdown HTML的`class=katex`计数也为60；四先修id/title/实际URL、related ID、正文内链、H1、六解答全部通过。无网站构建或浏览器验收。
3. `rl-training-course-chapter-check.py`：只用标准库核正文四行表、真实SFT/采样/预算计数、首步证据、选中/去重测试、参数/数组算术与六题。第4题及第3题梯度含义明确是作者语义核对，未虚报新数值实验。
4. 唯一Python块是结构摘录，依赖正式运行时张量；其8条赋值AST与已运行`Trainer.update`逐项相同。没有为了文章再实例化模型、前向、采样、求导或训练。三条CLI与已完成入口相同，仅换新输出名；未实际执行my-run再次训练。
5. 旧研究读取范围保留 `rl-training-course-reading.json`。本轮全文读批准、固定设计/恢复说明/提纲、Lab28模型源码与自己三模块/README；当前第十一编设计全文；正式1003/1010/1105/1106/1107只核metadata/采用段落与路径，没记成新通读。未新增上游论文全文阅读，论文方法沿用前章已冻结研究，不把本原创实验冒充论文复现。

## 本次交接文件

| 路径 | 字节 | SHA256 |
|---|---:|---|
|`research/reading/rl-training-course-1108.md`|40437|`5bcfa20f94e439776e6a18009609ef95a3504467d8ebb018ce40a77fa9a227cf`|
|`research/rl-training-course-chapter-check.py`|6055|`301291dc742a9c30ab5b1a20934d5612c46385759adb4f9ad619b1005afcf461`|
|`research/reading/rl-training-course-chapter-check.json`|1874|`fe002aa96cd3afa8ecd51fb4448ea3c92b10954677b08c6ae4db1f4bb7e93119`|
|`research/rl-training-course-math-check.mjs`|3065|`32d9959f90d6ce239cfdbd7ebdf7870c28398f0932ebbaaed3f402669e38caf5`|
|`research/reading/rl-training-course-math-check.json`|495|`805650d9586e25c59aebfc267ea3209531f36809238a7840bc87571b25b6dc15`|

尚未验：正式docs的导航/全文搜索/手机宽屏/链接最终展示由root负责；GPU分支仅条件完整迁移设计；没有多seed、消融、额外SFT对照、峰值内存测量或更广泛能力结论。作者候选以上述SHA交接后保持不动；正式排版可由root另存调整。
