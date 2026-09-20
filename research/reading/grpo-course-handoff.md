# 1106 / Lab62 完整作者交接

2026-09-20。完整候选、有限数学实验、作者检查和 N1/N2 维护已完成；独立最终修补审阅与网站验收由 root 处理。作者没有修改 docs、Git、旧设计或旧报告。

## 候选与内容

`research/reading/grpo-course-1106.md`：37893 字节，SHA256 `9ea7378a57633d2b0cf63533676f8cbe05778dcfd0891a8d981039ffc10dcf99`。id 为 `course-group-relative-policy-optimization`，order 1106，建议正式页 `docs/zh-cn/course/11-reinforcement/group-relative-objectives.md`。

14 节从同题四份回答的具体评分进入组均值/标准差、含自身基线与 LOO、原始 GRPO、Dr. GRPO、DAPO、四种分母、动态过滤预算与长度惩罚，含六道完整详解和一个标准库示范块。原始论文方法、固定历史实现和本书机制例分别标清，不把配方多项变化当单因素证据，不用 0 更新推断训练效果。实际来源阅读见 `grpo-course-source-reading.md`；本轮采用 14 份已冻结研究文字，没有冒称自己再次通读上游所有论文/源码。

## 实验和检查

Lab62 是两参数三分支、G=4 的有限精确枚举，81 有序组对照独立 15 计数组。按预先固定 fixture 一次正常正式运行通过 25 项数学与 3 项存储合同；四个固定差分坐标、最大误差约 1.47e−11。0 自动求导/训练/critic/抽样。原报告 SHA `a29e018fb07f7094f7c10148747d44007ba5266938c272871a711de199e78214`。

原数值运行和相对/绝对保存 CLI 两次复核的实际范围见 `grpo-course-numerical-handoff.md`。初次数值冻结 SHA `f6639cba25b7aedc828cb3548781039bd53639ca232cee4d3d2ab3a6a37f743d` 保持原字节；它的三条 live 源后来修补，现在使用精确原字节归档映射维护历史关系，而非回写报告。

独立审查发现并修复两项维护缺口：优化模式可省略 assert、存储阶段后续失败时局部已完成记录未及时交到 driver。修复计划先存，三个原源码已归档；一次正常旧报告复核、两个 `-O` 拒绝、一次存储单元受控失败均通过。新的 CLI 是唯一当前入口，旧报告受准确六来源/四 provenance 约束，新 driver 有匹配新来源的维护计划。详见 `grpo-course-maintenance-handoff.md` 及检查 JSON。

作者原候选检查首次通过：194 公式解析/渲染、六题算术、五个梯度转录、唯一正文片段和先修身份。维护后的章稿只变两处运行/归档文字，`grpo-course-revision-check.json` 用精确逆替换将新旧字节及既有检查绑定，没有修改旧检查 SHA 或重跑数学。

## 最终冻结与未验范围

最终清单为 `grpo-course-freeze.json`，仅身份核验脚本 `research/grpo-course-freeze.py --verify` 核当前产物、依赖、旧数值冻结的明确归档映射。该脚本不重算目标/梯度或运行 Lab。旧 `research/grpo-course-numerical-freeze.py --verify` 的 live 源假设已不适用于修补后的目录，不作为当前验证命令。

没有新完整 driver 生成、真实语言模型训练、性能/成本测试、上游执行或通用故障注入；存储桩只证明预先固定第三变体失败的部分记录合同。网站构建、移动端布局、正式内链和最终独立审校由 root 负责。阶段快照不是训练恢复点，合成批流账不是 GPU 测量。
