# Lab94：跨进程接着保存学习卡

服务1512的输入已冻结，控制器尚未实现，当前没有results目录。它研究同一个任务中“提议已准入、dispatch已预留、工具已经提交、应用已接受回执”之间的区别，不把摘要中的“完成”当持久事实。

- CONTRACT.md：状态/事件、事务、10个进程退出边界、回执/未知、缓存/权限/记忆及报告合同。
- scenarios.json / expectations.json：52个作者场景和预先声明的终态、计数、效果；raw/保存11份完整原始提议。
- schemas.json / state.sql / tool.sql：严格结构及两个作者实验数据库。answer.schema.json原样复用Lab93。
- contexts.json / memories.json / template.json：三种上下文条件、9条带范围/版本/撤回的记忆及过滤约定。
- negative/ / negative-cases.json：24个完整非法输入及应拒绝的层，均不启动worker。
- generation-design.json / MODEL-DESIGN.md / model-ledger.sql：18组CPU至多GPU实验设计，以及未来模型请求持久化布局；默认不加载模型。
- input-freeze.json：完整文件身份；不要通过重跑author脚本覆盖冻结输入。技术修正须另记原因并保留前版。

在仓库根目录可运行作者静态检查：

```powershell
& '.\.venv-dense\Scripts\python.exe' -X utf8 -B 'research/check-application-task-state-inputs.py'
```

该检查只校验输入/来源/预期映射，执行内存SQLite DDL语法检查；不产生进程恢复或模型结果。当前已通过的范围及首次失败修正见research/application-task-state-input-static.json、research/reading/application-task-state-input-author-review.md。独立复核仍待。

未来run.py将真实运行隔离worker，实际保存退出码、消息、预算、两个数据库与报告。不能用expected文件当结果，也不能把保存卡片的机械完成当语义正确。来源身份继承Lab93作者资料；上游参考原件仍只存忽略目录.references。
