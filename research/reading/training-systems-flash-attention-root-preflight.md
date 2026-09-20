# Lab70首次执行前接收

2026-09-20。root完整读mechanisms.py、run_lab.py、config.json、README及作者check/handoff，重新完整读原design与独立设计审查，实施补充逐项对照。三份生成来源和解释README的现行SHA与作者交接全部一致，结果目录尚不存在。

静态核到14F/2B：8次dense与6次tiled，6差分已包含，1次完整标量Jacobian与1次D重建；两B复用已有缓存，不另调F。score/mask等基础函数共用，dense不调用摘要，Jacobian不调D；五合法集合有独立显式答案。空行在exp/log前跳过，空摘要使用None，两个扰动各自deepcopy，LSE移位与输出不变分开；38梯度和FD门限保持原设计。

保存从源码目录寻址；唯一输出目录拒覆盖；运行前记录三个来源和四设计，函数边界记attempted/completed并阶段落盘。只读verify不进入数值模块，可另一cwd读取同一包，且不称独立重算。README与原生成源分别计身份，便于后来只改状态。异常与强杀的保存限制已明确。没有为了预检执行机制、指数、CLI、模型或GPU，没有放宽容差或更换fixture。

将先私有push固定实现和审查，再执行唯一reference-v1，失败保留现场，不自动重试。本文件为运行前范围，不能由后来结果反推当时已验证成功。独立代码审查另有文件，实际运行与保存复核写后续root-results。
