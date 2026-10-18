# Lab114独立发行合同

2026-10-19，父067e5da1。此批接续已验收的源码Vue/HTTP流程，保留原源码与旧Lab96轮子。

- 新发行llm-evidence-assistant==0.1.0.dev1，Python>=3.12；依赖原llm-study-assistant==0.1.0.dev1、Pillow==12.3.0、jsonschema==4.26.0。不把旧包改名或复制到新命名空间，不从仓库父目录寻找旧源码。
- 打包当前入口依赖闭包；只把内部导入改为包内相对导入，业务实现与原源码做AST等价核对。新bridge检查已安装旧包版本/路径/Store/jsonio身份与旧包清单。新包携带自身文件清单并验证安装身份。
- 提供llm-evidence doctor/serve/workspace/model/asr/import/resolve及python -m入口；Web后台子进程使用所配置Python环境中的同一版本包。基础安装不引入Torch/Transformers或Whisper，不下载权重，不自动生成答案。
- 预编译Vue资源、两份模型锁、来源/许可在wheel中；sdist还带可重建前端源码与刷新清单脚本。排除上游快照、权重、凭据、工作库、虚拟环境、node_modules和测试结果。先sdist再从sdist构建wheel，核对两种归档实际成员。
- 使用新的仓库外隔离venv安装新轮子与旧依赖轮子，记录pip解析的版本和产物SHA。清除PYTHONPATH/PYTHONHOME，不用editable安装，不把源码路径临时塞进sys.path。
- 仓库外真实检查doctor、命令入口、HTTP原件上传/选区/准备/明确操作者候选/逐句审核/保存与原回执、重开历史/撤权；缺可选依赖的模型入口需保留失败状态，不伪造生成。补实际已安装界面浏览器回看、断开与停止，原源码界面矩阵不重复冒充安装检查。
- 任何失败保存现场并限定修复；包内资源缺失/破坏应在业务写入前拒绝。完整模型、独立ASR质量、多GPU运行和B听核不由基础安装检查代替。安装通过也不等于1618正文/整书完成。
