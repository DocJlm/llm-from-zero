# 1111来源采用与实际读取

2026-09-20，作者制作中。只读本章采用的工程概念，不审计整个RL框架，不运行上游。

## 本地范围

全文读取`research/curriculum-reinforcement.md`、`docs/zh-cn/resources/memory-ledger.md`；后者首次组合输出有截断，已经单独重新完整读取。

全文读取`rl-training-course-design.md`、`rl-training-course-design-handoff.md`和`rl-training-course-root-approval.md`。设计中的“等待审批”与root后续批准分开：当前Lab65已经获准实施，但本章不读取或预测其模型成绩，只采用设计作为小型流程例。复用上一批1109作者对R1/MiMo/OLMo公开阶段的研究，不把本轮记成新论文全文通读。本章不使用这些家族未核实的训练显存/吞吐数字。

1109的静态渲染检查脚本全文读取，用于复用本章Markdown/公式核验方法；不会执行其旧实验或修改冻结文件。

## 新固定官方工程来源

官方仓库`verl-project/verl`，GitHub页面`currentOid`固定为`f3d9b56e789c39a06c4b87cc367bae02bac9102b`。首次GitHub API返回403限流；`docs/workers/engine_workers.md`返回404，改为实际rst路径后获取。获取范围/字节/SHA在`rl-resources-course-acquisition.json`，快照在`.references/rl-resources-course/`，不提交。

- `docs/workers/engine_workers.rst`：249行全文。采用职责选择、训练/推理worker、权重同步、加载卸载的接口含义。文档说共置不证明全部张量共享；正文明确这个边界。
- `docs/advance/fully_async.md`：实际阅读1—260行；网页入口还查看了支持模式/关键指标。只采用生成和训练分离、队列、参数同步、长尾、部分轨迹与陈旧数据的解释。未打开其中SVG图片，未读后半完整配置/实验表，不引用其2.35—2.67倍速度或128GPU结果。第260行末句未完整采用。
- `docs/algo/rollout_corr.md`：实际阅读1—121行；网页入口还定位说明。采用相同权重不同后端/精度也可能产生概率差异、rollout与训练anchor分开；不据该概览声称任意分布差异都可无偏修复。其余预设、实现、数学文档未审读。
- `verl/workers/engine_workers.py`：实际阅读398—430、452—502、534—839行。首次较大输出在更新权重末段被截断，已补读649—691和785—839，因此本条范围完整。具体核`init_model`按role构建actor/ref/rollout、`compute_*`/`update_actor`入口、`update_weights`的导出/传输、恢复权重、CPU卸载及KV恢复顺序。未进入后端实现，不声称已验证运行时显存峰值、零拷贝或所有LoRA路径兼容。

这些是采用范围，不是整个库通读；上游断言、注释和网页文字均作为待判断资料。正文不用上游命令做安装教程，也不把接口存在当作语义/性能实测。

## 原创算术边界

本章的8题×4回答长度表、31,040参数的数组规格、1B/7B的状态账、KV和假设流水线时间均为教学条件。数字统一放入一份标准库检查；不会实例化网络、估算用户设备或把假设时长叫实验记录。每张表旁边写出可计项与未计项。性能、收敛、可行部署需要真实完整循环才能确认。
