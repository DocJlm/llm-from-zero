# 1101/1102 与 Lab58 作者执行记录

日期：2026-09-20。记录者：`rl_foundations_primary`。阶段：作者候选完成，等待root审校与网站验收。没有修改docs、根README、Git或部署。

## 输入与授权

先完成 `rl-foundations-course-lab58-design.md`；root完整阅读后明确批准按固定设计实现运行，见独立approval记录。初始数学来自已见的概率树，非盲测。两轮uniform位置是人为构造的输入，未包装成独立随机抽样。

固定输入文件SHA：`c9008fae150983ca13ed165bf3fc69b086307c3c6e604adfe708c3c9ac015296`。三个初始logits对应概率1/3、3/4、1/4；奖励、学习率.1、三配方、各两步均按设计执行。未看完结果再换输入或调参。

反例的归一化口径在实施批准记录中已具体化为“16个动作项直接平均，与8个回合各自求和再平均相比”。没有另外先把每个奖励除2；若再除2会变成另一个尺度错误。原设计措辞较口语，实施记录明确保留实际使用定义。

## 实际执行

首次正式命令：

```text
.venv/Scripts/python.exe -B -X utf8 labs/58-policy-gradient-tree/run_lab.py --output-dir labs/58-policy-gradient-tree/outputs/cpu-formal-v1
```

退出码0。Python3.12.10、PyTorch2.8.0+cpu、CPU float64、单线程。正式更新6步，另外3个新进程各重放对应配方第2步，不算延长训练轮次。没有GPU、联网评分、随机训练种子扫描、上游代码导入或其他模型训练。

report.json SHA：`f7965e1a59145b7ac4059aafb1e81d77c0d27fa0b7870c1a3447ddac7425e356`。

| 配方 | 第1步上升方向 | 第1步后J | 第2步后J |
|---|---|---:|---:|
| exact_expectation | (0.5555555556,0.25,0.25) | 1.3770923345317807 | 1.4224320613086932 |
| fixed_tape_full_return | (0.5,0.25,0.375) | 1.377061838842171 | 1.4202381954041596 |
| fixed_tape_reward_to_go | (0.5,0.28125,0.375) | 1.37785858507982 | 1.4218964943793715 |

两采样配方第1轮轨迹均为AA/AB/AA/BA/BB/BA/BB/BB；第2轮均为AB/AA/AA/BA/BB/BB/BA/BB。这里恰好路径相同；代码没有强迫两配方在参数变化后沿相同路径走。

30项检查：初始Fraction解析参照1项、6份完整步骤记录的独立oracle、18个差分坐标、3个新进程精确续训比较、2个错误做法反例。中心差分h=1e-6，最大绝对误差`1.780904312909115e-10`，门槛2e-8。实际训练端对每条路径计算logp、Torch反传；标准库oracle用独立多项式/score构造，未调用训练函数作为答案。

随后执行`verify_saved.py`核对现有记录，退出码0、30项一致；没有追加优化器更新。

## 章节检查

候选正文：

- 1101 `research/reading/rl-foundations-drafts/learning-from-scores.md`，21,516字节；SHA `6f753fc72489e57d270d08db804d3f07026148e836ffb5e26e6f23ec885e37f9`。
- 1102 `research/reading/rl-foundations-drafts/policy-gradients-from-expectations.md`，28,088字节；SHA `f385b492ca568f59b090331d78009b7fc34fe55f5589be3614243a6a04800197`。

`rl-foundations-course-chapter-check.py`实际执行两章4段完整Python代码，其中Torch片段只反传不更新；与报告对应样本/梯度/loss核对。21项作者检查通过，另验证示例命令CLI参数存在。每章6题和完整解答，总12题。练习数不当作内容深度的替代。

`rl-foundations-course-math-check.mjs`在拟接入URL上映射候选，检查已有文章＋两候选的元数据、引用和先修DAG。1101有27个公式、1102有94个，共121个；严格KaTeX解析与实际Markdown渲染数量一致。内容中的本地链接、现有相关ID均通过。此检查未修改catalog。

## 未完成和限制

未接入docs、未全站构建、未做浏览器/手机/搜索/导航验收，也没有把候选标成完整首版。root接入后仍需检查长公式换行与移动端。

1103未写；GAE、TRPO原论文未新增阅读。两章只把已核过的score-function与有限轨迹reward-to-go讲完整，不提前声称baseline/GAE/PPO实验已实现。既有 `rl-foundations-primary-*` 研究冻结包未修改。

上游一手资料见原研究包与候选sources。原始PDF、文本、图像和上游源码未复制进labs；Lab58为原创机制实验。
