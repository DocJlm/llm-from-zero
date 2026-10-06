# Lab94首次运行暴露的Windows启动器边界

2026-10-06。development-v1实际跑完52场景但0个通过完整验收，d42928返回exit1，989个非总报告产物。失败不是模型或SQL语义成绩：父驱动器将Popen.pid当作解释器PID，Windows虚拟环境python.exe另起真实解释器，两者不同，被严格协议拒绝；因此有故障的场景没有进入后续恢复。保留全部原始stdout/DB/失败检查与当时六模块源快照，不给这轮补造通过或改expected。

cc7a24核N01：Popen记录29724，worker自报13008；该worker的原stdout/完整结果实际显示final_submitted、p2/d1/o1/v1且exit0，但协议未放行，报告工具入口为0只是未采信/未解析出有效协议事件，不应拿它当“工具没有执行”。真实stdout仍保存3512B。整体failure解释优先于失败检查中的观察计数；下一正式报告只使用已验证身份的事件。

采用原件固定CPython v3.13.7：PC/venvlauncher.c与Modules/getpath.py，身份见launcher-acquisition，实际采用范围见launcher-ledger。6d118e首次定位段未覆盖完整函数；1148e8完整读venvlauncher的smuggle_path324–346、launch381–461，以及getpath的ENV_PYTHONEXECUTABLE/ENV___PYVENV_LAUNCHER__分支303–324。不计整份源码通读，其他定位行不作为完整功能研究。

smuggle_path把启动器自己的路径放进进程环境__PYVENV_LAUNCHER__；launch用CreateProcessW启动原解释器，等待该子进程并返回其退出码。该版本还建立带KILL_ON_JOB_CLOSE的job；不能一概声称杀启动器必然留下孙进程，也不能依赖该实现替代本实验的直接进程身份。getpath分支保留真实base_executable，并用环境给定路径作为sys.executable/venv发现依据。

因此改为Windows且实际处在venv时，Popen直接启动sys._base_executable，仅在这个新进程的env副本中设__PYVENV_LAUNCHER__=原sys.executable，不改全局环境、不换依赖、不放宽PID条件。worker启动事件额外记录解释器、prefix、jsonschema位置；受控退出/超时只针对亲自持有的Popen。

129e4c执行三个限定探针并通过：直接启动PID44980与os.getpid一致，prefix仍是原venv，jsonschema仍从原venv加载；PID40632 flush后_exit(73)，实际返回73；PID12316先ready后睡眠，父0.5s超时后kill并communicate，确认退出码1。它们只证明当前Python3.13.7下这三次本地行为，不是Lab94恢复、模型或跨版本支持测试。原始报告research/application-task-state-launcher-probe.json及脚本SHA保留。

原件：[venvlauncher.c](https://github.com/python/cpython/blob/v3.13.7/PC/venvlauncher.c)、[getpath.py](https://github.com/python/cpython/blob/v3.13.7/Modules/getpath.py)。默认模型请求仍为0；冻结63输入没有修改。
