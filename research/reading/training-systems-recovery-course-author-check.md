# 1215 课程候选：作者检查

2026-09-21，作者root。文件 `training-systems-recovery-course-candidate.md`，30290 B，SHA256 `fc41906f229dd850a9b7be31a1703000d0112560d48115b71b949c02dd0dbf7d`。id `course-training-plan-and-recovery`，order1215；预定formal文件 `docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md`，目前未创建。

全文写作/复读覆盖11节、6道展开详解和1个深读。资料采用刚接收的1215固定研究，原始来源范围继承reading，不声称本人重读整个DCP实现。正文新增是假设配置的纸面推导、状态清单、控制顺序代码、练习；没有新增训练或恢复程序。

## 纸面技术检查

- 唯一参数N=2^20、对象K=16、四等组、FP32四大数组，每对象step；C数组除P但step不除。每设备H分别26/22/15 MiB加64 B。
- C的2 MiB工作区明确含完整组梯度和RS输入各bG；gathered参数另加bG，RS输出使用已留梯度分片，没有把参数与梯度同时算进同一空间。
- 环发送口径每rank、接收不重复；B4 MiB，C6 MiB，四组已经求和，不多乘4。不据字节预测速度。
- 同一全局目标Q=40960；12/8/10秒仅题设。吞吐约3413.33/5120/4096，设备秒12/16/20。24MiB与11秒下B/C可选；24MiB与15设备秒下无可行方案；练习改18后仅B。
- 更新边界无梯度保存的model+Adam载荷12/12/6 MiB各加64 B，不等于DCP实际磁盘大小，应用状态大小未给定。
- 保存的三层结论、Stateful责任、key层级、全参与group、metadata完成、最后Future.result、world size/RNG/数据分配限制分开。
- Python仅控制流示意，默认stager、普通张量与自定义app合同明确；最后finally等待，未把done当成功。提醒实际异常收尾保留两份诊断。本例不是完整分布式可运行训练。

## 实际静态检查

KaTeX strict逐式解析与Markdown实际渲染均42式；4个正文站内链接存在，3先修与5related ID存在；6详解、7details。唯一Python代码块经AST解析通过，未import Torch、未运行代码。没有新增实验/资源汇总求值脚本、恢复、通信、模拟或GPU测量；表中数值是作者纸面代入。

尚未独立审查、未进入formal、未全站build、未浏览器验收。冻结研究结果栏不改。先私有备份，再按独立审查修正文稿；不把候选或push视为完整首版。
