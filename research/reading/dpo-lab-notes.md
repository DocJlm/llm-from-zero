# 1007 / Lab55 作者制作与验证记录

2026-09-20，`/root/read_foundations`。本批只改新Lab55、DPO候选正文与dpo-lab维护路径；未改docs/导航/共享环境/旧Lab/已冻论文设计，不commit/push。候选完成不等于网站验收，后续由root独立审读和集成。

## 设计与实际输入

先核root已审的6份设计文件（freeze SHA `c4713de6f8e1cc7dff15dcb5f0b8f99e5df7e4c7b93234795ed5c1173cb24aee`），再创建Lab输入和source identity。`fixture.json`保留所有数值/字符串/顺序，仅将历史design-only状态改成固定输入状态，并记录原fixture SHA；不是根据结果改数据。

固定V10/context8/width8/heads2/hidden16/layer1、untied840参数、seed5501。初始随机权重按Lab28以float32产生后转换float64，policy/reference深拷贝，同值不同存储；reference无grad。policy head按固定模7公式扰动，四pair、8序列、回答含EOS长度3或6、共30有效目标、外层除4。没有验证/测试选优，没有调用Lab54成绩/权重，没有挑种子。

正式过程只做SGD lr.05、无momentum/WD/裁剪的一次更新。其他β/微批/恢复检查均从同一个诊断状态创建独立副本，不是把多个检查串成追加训练。初始化/恢复构造在局部RNG上下文内，主训练无随机采样、Dropout、乱序；没有运行GPU、模型下载、API、上游训练器或安装依赖。

## 正式结果

当前正式包：`labs/55-dpo/outputs/cpu-formal-identity-v2/`。

- report SHA256 `cc5281bda7c31f56a4987cad1214ac1fded0c7dce92a76c2f880433d1af83b3c`。
- policy/reference最初相同，4个margin严格0、loss=log2。诊断扰动后margin `[-.0452134198,-.0100655233,-.0450863558,.0701649075]`，其中非零保证并未靠m0特例掩盖符号错误。
- 一步loss `0.6972066077807582→0.48346172832932444`；更新后margin `[.7800918821,.0313233495,.3914791199,.8280770805]`。这是固定构造4对上的损失，无泛化结论。
- 全梯度范数2.3418653179253397；输入PAD embedding梯度0，prompt“解释”行约.4519587237；untied输出PAD类别梯度范数.0772529310。后者仍在10类softmax分母内，不能一起抹零。
- reference全部grad=None，前后完整数值指纹均 `503d07132b803365a11335681202881aec1cf7ad80baae1a3aa2b41aebf961bb`。
- Lab28只有普通因果mask；本例严格右PAD且有效目标在前。改所有右PAD ID对有效logits影响0，逐条裁掉PAD的raw logits差2.22e−16；未来token干预对先前位置/其他batch影响0，相应hidden禁路径梯度0。

## 独立计算怎样验证

`oracle.py`没有torch/NumPy/上游导入，以标准库逐项求和实现embedding+位置、LayerNorm population variance、QKV、多头因果softmax、residual、erf GELU、FFN、最终LN和head。全部参数由同一已保存的数值快照输入；重复candidate只在一次前向内部缓存相同值，不跨参数差分缓存。

全模型raw logits与PyTorch最大差2.78e−16。独立loss/logit梯度推导验证640个raw logits，最大差4.16e−17；30行监督、34行忽略或最后位置，忽略行10维梯度严格全0。640不是参数数，不冒充840参数差分。

正式全部840个参数以h=1e−5做标准库中心差分，17张量各有完整数值梯度、坐标数、最大差、最差坐标和实际耗时。总体最大差约8.68e−10，低于预定2e−7；没有按运行时间抽减成方向检查。`verify_saved.py`不调用主程序build_report或原差分函数，另以h=2e−5、倒序逐张量和坐标复算全部840项，最大差3.546232862916554e−9；还逐项重算 `after=before−.05*grad` 和更新后logits/loss。

3+1微批的两批均值分别乘3/4、1/4，梯度最大差5.55e−17、一步参数最大差2.78e−17。错误等权两批均值的梯度最大差.2409819958、参数最大差.0120490998；结果真实保留，不要求每个坐标都不同。

有限三候选Gibbs手算得到Z2、最优(.25,.25,.5)、BT第三胜第一2/3；候选目标差等于βKL。长度mean反例来自有效前缀树，sum margin+.18232156变mean−.12232820。独立三logit标量模型真实一步使chosen.25949646→.23986334、loss.12692801→.10131787；报告明确它不是840参数模型的成绩。β探针保持同一模型参数，不重新优化，用于区分固定参数梯度极限与固定奖励最优分布。

## 保存边界与真实失败历史

第一次quick跳过840差分但完成其他模型计算，保存后weights_only=True读入失败：`torch.__version__`是TorchVersion对象，pickle保留其类身份。旧源与两partial checkpoint保留，未用不安全加载绕过；仅将版本元数据转换为内建str。

第一次正式完整运行数值全部通过。随后输入边界检查发现identity只哈希磁盘fixture，不能拦截内存labels的改动；已保存静态反例、旧源和旧完整输出。修复为完整内存fixture规范JSON SHA，并深拷贝identity防止共享字典事后变化。最终版新建`cpu-formal-identity-v2`；独立验证确认两次正式核心数值完全相同。详细原始失败路径见`dpo-lab-failures.md`。

最终step0/step1身份含词表顺序、数据/标签、β/分母、model/update config、source SHA、runtime版本/精度。完整13组行为检查覆盖错误float/bool标签、空目标、越界、非有限值、EOS/PAD、跨prompt错配、同大小但换词表、改标签/pair顺序、错reference、SGD参数组、非法step、identity快照独立等。

实际从磁盘step0以weights_only=True重建policy/reference/SGD再更新，全部state与step1一致；加载step1到目标step1不重复更新。这是确定性一步，不声称async DataLoader/在线采样/多卡或长训练恢复已经覆盖。

## CLI、代码块与正文

- `dpo-lab-saved-verification.json`：完整840独立差分、640logit、全部840更新坐标、磁盘重放、异cwd quick核心值一致、覆盖拒绝与报告hash不变。
- `dpo-lab-cli-validation.json`：在独立临时工作目录执行默认**完整840**路线，17条进度均出现；全部非耗时模型/梯度数值与正式一致，cwd无新实验文件，磁盘保存标记not_requested。解释器import缓存不作为实验输出。
- `dpo-lab-behavior-checks.json`：13组有实际行为和负例的检查；没有用组数代替梯度正确性的证据。
- `dpo-lab-content-validation.json`：正文3个完整Python块在独立临时目录运行，输出与讲解一致；4个内部链接按正式目标路径解析存在。6个details容器只是结构计数；六份解答由作者逐题核算。
- `dpo-lab-math-validation.json`：20条display、91条inline，共111条KaTeX严格语法通过。不意味着手机宽度或浏览器已经通过。

作者逐段末检覆盖：KL方向、Gibbs支持/有限Z、最优分布与有限模型区分、同prompt Z抵消、奖励零点、输出head/PAD区别、首个回答标签、回答sum与pair mean、chosen绝对概率、β极限、p17符号问题、确定性恢复范围。修正长数值公式为分行，练习6比值按真实算术舍入为9.378。没有把论文原错误值写成教学保证。

## 原始资料身份

直接复用本人已冻结DPO v3全文27页/全部5图10表阅读与官方固定commit13文件阅读；不再虚增全文计数。Lab55 sources给原文版本/代码SHA与范围。设计阶段再次完整读取本项目Lab28 decoder接口，以及1006协作设计用于知识衔接；它们不算新读一篇原论文。

安装说明沿用本代理LoRA/QLoRA制作时已经核过的PyTorch官方Previous Versions的2.8.0小节：Linux/Windows CPU索引与macOS普通torch2.8.0包分开。不宣称本批新全文读了整页，也没有在macOS/GPU运行本实验。当前正式checkpoint身份按原CPU版本保存，其他版本应自行创建新输出再验证，不能冒充同一数值环境。

未完成仍是root整章/源码独立审阅、网站构建/搜索/移动端验收。后续更大真实SFT模型、偏好数据研究、PPO性能对照、训练成本和在线采样均不在本次一小步结果范围内。
