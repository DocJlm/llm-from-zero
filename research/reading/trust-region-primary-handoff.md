# KL 博客与 TRPO 原论文：1104/1105 研究交接

2026-09-20。限定研究任务完成；没有写正式 docs/labs，没有执行 Git，没有运行上游或真实 RL。本包不修改已经冻结的 GAE、PPO、GRPO 资料。

## 完整阅读与身份

1. **John Schulman，Approximating KL Divergence**：作者原站 `http://joschu.net/blog/kl-approx.html`，正文显示 2020/03/07。原始 HTML 全文、全部公式、两张表、12 行 Python 已读；作者主页正文已读作身份确认。原始 HTML SHA `b9127090ecd32cd6ca742288ddb932e4a8f33ca9e43a9f758b2dbc314cffd509`。未读转载代替原文。
2. **Trust Region Policy Optimization**：官方当前最新 arXiv `1502.05477v5`，2017-04-20；v1 2015-02-19。本人 16 页 TXT 与原页 PNG 全读，Appendix A–F、两种证明、Figure 1–5、Table 1–3、Algorithm 1 和参考文献条目均在范围内；p7、p16另读高分辨率图。PDF SHA `c228ad36d9d46972b898c96d58b5929c51b54cc43fd42f01d751b36f434bfa4a`。
3. **作者相关实现**：复用作者 Gist 明确指定的 `joschu/modular_rl@50cdfdf375e69d86e3db6eb2ad0218ea6aebf371` 相同字节快照。本人本轮完整读 `trpo.py` 155行，局部读 `core.py:185–312`，Gist writeup 全文。它是作者2016后续TRPO+GAE实现，未确认对应原论文训练代码。本次没有安装/导入Python2、Theano或环境。
4. **既有研究对接**：全文读 `rl-foundations-primary-paper-notes.md`、`rl-foundations-primary-code-notes.md`，以及 GRPO 算术设计、结果说明和结果 JSON；SpinningUp manifest仅读前38行作固定提交定位。没有把其他代理的原论文全文算成本人的新通读；没有重跑已冻结GRPO四坐标差分。

阅读台账：`research/reading/trust-region-primary-reading-ledger.json`。每页有不同的实质观察和对应文件 SHA，获取时的“未读”清单保持原样。

## 交付文件

- `research/reading/trust-region-primary-kl-notes.md`：三种分布、k1/k2/k3数值/方差/支持集/梯度、博客表格与代码边界、token和序列KL、前缀分布。
- `research/reading/trust-region-primary-trpo-notes.md`：两状态教学例、性能差恒等式、理论界、coupling/矩阵证明、最大到平均KL近似、Fisher/CG/线搜索、共享参数、固定代码范围。
- `research/reading/trust-region-primary-figures.md`：全部原文图表与样本/资源/比较口径、准确未解疑点。
- `research/reading/trust-region-primary-arithmetic-design.md`：实现前固定输入及预算，SHA `de42f0305893853d28f3b6e19708cdb65626371a80d8b0149ec0289a5b5302a6`。
- `research/trust-region-primary-arithmetic.py` 与 `research/reading/trust-region-primary-arithmetic-results-v2.json`：最终原创标准库检查及结果。
- `research/reading/trust-region-primary-freeze.json`：本次最终身份清单；用 `research/trust-region-primary-freeze.py --verify` 复核，不重跑检查。

## 适合直接进入教学的具体关系

- old/current/reference必须分别说明用途；对KL写清方向、采样分布、参数依赖、前缀权重和聚合分母。
- 固定q=(.2,.3,.5)、p=(.1,.6,.3)时，k1/k3期望=.186098094，k2=.185348958；固定q时k1/k3对p的期望梯度同为p−q。不能推广到q=current也随参数变化的情形，后者直接引用既有GRPO检查。
- k3无偏需要`E_q[p/q]=1`。q=(1,0)、p=(.5,.5)破坏支持集条件，k3比正确KL少.5。另一个正支持例中，k3方差242.405，k1只有.0476556，说明“永远低方差”不成立。
- 博客的`.5(log r)^2`生成函数在r>e不凸，严格范围是局部二阶Fisher近似。示例代码的truekl方向与q采样公式反向，等方差平移正态恰好相等；不把此巧合搬进通用实现。
- 两步序列完整KL=.1489401544，换旧前缀权重后=.1302959449；即使局部全词表KL准确，完整序列梯度仍有前缀概率导数，根处额外−.0149153676。
- 共享一个参数的两状态例，平均KL=.013448014<δ=.02，最大KL=1.325002747。平均约束不等于最大约束。
- TRPO真正的理论单调条件是改善`L−C·maxKL`这个准确下界；实用平均KL/有限样本/优势估计/非线性近似已偏离。只提高surrogate且小于某个δ，不自动证明真回报提升。
- 二次预算=.5的建议步，实际KL=.975853848，需回溯；半步实际KL=.190622392才通过。接受候选要同时看实际约束与surrogate。

## 固定历史代码的重要范围

`trpo.py:90–92`传给linesearch的函数只返回surrogate；105–124行没有检查实际KL。93行取得搜索返回值以后，**95行又无条件赋值`theta=thprev+fullstep`**。这直接阻止把该固定源码当作“已正确实现论文附录C约束回溯”的证据。

这是一条必要的静态调用链观察，没有运行作者代码、没有推测其真实训练失败频度，也没有扩大审计其他模块。GAE旧包原字节保持，补充发现只记录于本包。

## 实际检查与留存过程

最终 **51项关系通过，15个中心差分坐标**，最大误差 `4.976002943024582e−11`，门槛2e−8。包括两个2×2方程/占据分布、2次CG、2个固定回溯候选、两策略各100步分布推进；没有抽样随机数、梯度训练或优化选参。

结果 v2 SHA：`52e73196dc5e69f292b1720fd9f1a190cf37626384580918063626fdc1aa8efd`。

首次51项也通过；自审发现其中“转移矩阵差可严格小于2TV”只检查了正的2TV，没有显式构造转移矩阵。于是保留原脚本为 `trust-region-primary-arithmetic-v1.py` 与原结果 JSON，再把该检查加强为两动作同到状态0的矩阵计算，输出v2。固定设计、概率、数值预算和其余关系未改；不是首轮失败后挑选输入，也不声称独立代理复核。

博客获取先遇HTTPS超时，直接HTTP成功。第一版HTMLParser被原站自闭合script标签影响，只导出96bytes导航；这个失败派生物保留，未用它作全文依据。本人直接读取16730bytes完整HTML，随后body范围提取产生6258bytes正文。页账明确两个版本，不覆盖旧记录。

PDF提取提示旋转文本、Poppler提示两字体未找到；全部页图已实际查看，公式、图表仍可阅读，且用高分辨率复核两页曲线。正文文本提取不单独承担图表证据。

## 未验边界

没有原论文训练复现、视频观看、原始多seed日志、现代RLHF训练或性能测试。未读参考文献的全文、旧库未选模块、网页外链不算已读。本文证明式中的转录瑕疵按完整推导处理，不能把notes说成上游勘误已经由作者确认。

实验表中的Walker状态18/20维与SP预算1M/10M不一致、图误差棒口径、Atari单次run都保留。新章节可以避开未解精确条件，不能编出某个隐藏设置。源快照只在`.references/trust-region-primary/`，不提交上游内容。研究包可供root接管审读、写1104/1105；完整全书goal仍由root管理。
