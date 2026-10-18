# 首次构建日志范围

首轮6bbfda→efdd3b构建进程退出0，归档成员/SHA/依赖字段检查通过，但subprocess文本读取线程遇到UnicodeDecodeError，build-command.json的stdout为null。不能称其完整构建日志已保存。v1源码/结果保留。

build_distribution_v2以字节捕获并保存stdout/stderr原字节，同时给构建子进程显式UTF-8环境；新增--existing-project在同一源码身份上重新构建，无需重新生成或覆盖旧项目。v2归档与报告独立存新目录，后续安装使用v2实际产物，不把旧报告改成修复后的结果。

V2构建退出0且stdout/stderr原字节完整。stderr另记录Windows WinError32/145，发生在setuptools删除临时sdist展开目录；a0df3d核对绝对来源/目标后把剩余文件移动到results/distribution-build-v2/cleanup-residue保留。实际sdist、wheel成员和安装检查均通过，不把清理告警描述为没有告警。
