# Lab72 root静态接收

2026-09-20。root全文读取model.py54行、driver672行（1–240、241–460、461–672）、config266行、README131行以及作者检查/交接。源码已随私有提交0fd84ab6fcfc68165bca92b1b8e382a1e812ed24备份，远端一致；独立代码审查另行进行，尚未首次执行。

实际标准库AST解析两Python、JSON解析config与四文件SHA核对均通过：model778a6528…44950，driver853ca0aa…ad868，config7ce8d2c3…a8c06，READMEa8bf1ba6…5d78，完整身份见作者handoff。本记录不把静态检查称为F/B/通信通过。

逻辑接收：54参数字面初始化，rank1偏移仅构造前；CE整理类别维度并保存有限值；参照直接mask总和/N，候选独立写P*mask总和/N，共享的是模型/逐CE。两个微批同窗口N，first F/B同在no_sync，第二B结束后保存完整梯度并step。各案例从初值重新开始，参照2F/2B/2step，候选8F/8B/4step仍只是预算。

boundary先保存attempted、返回后记completed与数字快照；三个角色独立写进度。parent先两参照再spawn两个worker。来源config在导入数值前保存；已存在输出目录拒绝。FileStore父建ASCII临时目录，文件初不存在，Windows本地URI按文档；共享120s截止另有自有进程清理宽限，按已核绝对路径只unlink自己的store/rmdir空目录，不递归。

verify只读JSON/SHA/已存值关系，不走load_runtime/worker，不重新算CE；source_manifest基于脚本路径。它并非通用抗篡改验证。正常生命周期与完整坐标一起决定通过；0真实模型/通信/F/B/step结果。将等待独立审查关闭具体实现问题后唯一执行，失败保存、不自动改输入重跑。root未为本接收重新通读2020论文或全部上游源码，沿用已有阅读台账。

## 首次执行前的保存状态修订

root与独立审查定点确认：最终artifacts写入原在异常记账之外；普通写清单失败会CLI报错但run.json仍complete。现仅在该写入外加try/except，异常记录failed/write_artifacts与failure，保存run后重新抛出。若磁盘连run也无法保存，仍属已明确未保证范围；未加故障测试。

新driver35803B/678行 SHA26e852cdec28a8ed4124e79f58cbfac1c4a1697783eecf22e3982aab564ee582，AST通过；其他三文件和原作者交接保持原身份，独立审查做有限diff闭合。首次执行前另push此修订，没有在旧代码上产生模型结果。
