# Lab94实现与结果入口

配套课程：[《一个任务跨几轮，靠什么接着做》](../../docs/zh-cn/course/15-applications/task-state-and-memory.md)；[运行入口](run.py)。

冻结的README/CONTRACT记录实现前状态，按input-freeze.json保留原字节；本文件记录实现以后怎样阅读源码和结果。原63个输入不因运行而改写。

## 数据从哪里进入

run.py是父驱动器和验收入口；只有父侧读取scenarios/expectations/人工预期。worker-input只复制runtime所需白名单、原raw及冻结清单；worker不导入父验收模块，也不读取期望。原始输入副本、进程stdout/stderr、DB、checkpoint历史、实际messages与逐例报告留在每次独立results目录。已有目录拒绝覆盖。

六个模块：runtime.py负责严格字节/Schema/来源校验、事件reducer、事务、缓存与工具；controller.py负责当前权限、记忆/上下文组装和恢复分支；worker.py负责一个受控进程及flush后退出；harness.py只管理自己创建的Popen、明确屏障和进程结束后的作者变更；checks.py做父侧负例/约束/上下文检查；run.py最后逐例对比冻结预期和真实产物身份。

在仓库根目录运行（Python≥3.12并安装jsonschema）：

    & '.\.venv-dense\Scripts\python.exe' -X utf8 -B 'labs/94-task-state/run.py' --output 'results/新目录名'

默认全部52场景；--case N01等只用于定位开发失败，报告明确full_matrix=false，不能把局部通过称完整实验。目录参数的相对路径从Lab目录解释，必须在其results下。源码没有模型/API适配器，不启动Tokenizer/模型。CPU至多GPU配置和18run仍是完整设计。

## 实现中保留的边界

应用事件重建没有工具副作用；当前checkpoint恢复另从已核快照开始实际reduce尾部，trace保存起始seq与真正处理的事件序号。前置完整权威审计依旧读取并重放全日志，所以这里不声称缓存减少I/O或提高速度。坏缓存回到完整有效日志；坏权威直接停，运行计数为null，不能从坏投影补出可信数字。

Windows venv的python.exe可能是重定向启动器。驱动器在venv内直接启动已核sys._base_executable，并在新进程env副本设置__PYVENV_LAUNCHER__，保留原venv；PID仍须与Popen一致。采用来源和三个实际探针在research的launcher记录中。并发屏障遇到文件尚未出现或临时PermissionError只在原截止内重读，不吞身份错误、不延长预算、不另起替代worker。

同ID同参既在应用已接受状态测试，也在独立工具库直接检查两次调用只提交一份效果；opaque能力对照则确实允许两次产生两张卡，控制器因此在丢失回包时停未知。附加工具检查不混入52场景计数。

所有结果是作者输入下的本地程序行为。state终态与业务语义分开：S02把计划80次说成已经80次，引用文本存在也不能使结论正确。正式语义作者复核另见research维护记录；独立复核未完成。

## 开发记录不能抹掉

development-v1保留PID协议问题导致的0/52完整通过；development-v2保留4/5与并发屏障权限错误；development-v3只验证修复后的W01。reference-v1为52场景机械通过，但作者审查发现缓存标签不能证明实际尾部恢复，故后续实现补了真正的尾部reducer及直接工具能力检查。各次代码SHA与历史源快照均保留。最新可采用结果以research/application-task-state-lab-validation.json为准；没有该记录时不能据目录名推断通过。

## 2026-10-06 独立审阅后补充

未配对Unicode surrogate现在在严格JSON树检查中以input_invalid/unicode_scalar拒绝，包括字符串值和键；合法补充平面字符仍允许。Controller在保存原始字节后将其记作proposal_rejected，尚未进入intent/工具。原63输入与历史结果未改。

父侧正常执行/等待仍使用冻结的5秒worker、30秒场景预算；超时终止后另给每个已启动子进程一次1秒输出收集期限。无法确认退出或输出收齐时记录cleanup_unknown，不启动下一worker，不读取可能仍在写入的数据库；它不是30秒硬实时保证。新增真实受控sleep子进程超时检查与明确的收尾未知替身分开记录，见research/application-review-fixes-v1/cleanup/report.json；修复反例不计入原52场景。
