# Lab122公开研究入口与小规模流程检查接收

2026-10-21，父2876f74873de7227e8d18f58244f2f0231885db1，Goal active。从公开模型前置实现继续，正式仍260内容+7导航；本轮不重跑原创CPU148更新、1120份生成或1680题分词矩阵，不建立1708占位页。

## 完成的代码与决定

public_io/evaluate/engine/train/select/confirm六模块实现身份、逐题评估、完整更新检查点、单GPU/NCCL-DDP入口、开发选择和确认。使用既有固定Qwen/tokenizer/原创LoRA与public_steps。训练前冻结public-pipeline-contract-v1和单独的public-fixture-contract-v1；原科学合同、研究网格、原题与CPU证据不变。

全局16题按rank交错分片，原有有效目标分母与DDP平均修正保留；rank0验证绕开DDP wrapper，其余rank同步。完整检查点保存共同model/Adam/order/history和各rank RNG，full去掉共享lm_head重复项，full第0步引用基座；LoRA只存A/B和优化器状态，通过SHA引用基座。临时文件fsync/rename后写marker，没有marker或外部SHA不符不能恢复。

在首轮执行前修正第0步恢复重复追加验证的路径，并核rank排列摘要对应保存的order、marker步数、优化器设置及形状。加载前独占本次输出目录，加载/搬移时长另计；输出已存在不能写入。预检失败只到stderr，需要调用者保留命令。真实多rank失败处理没有实跑。

开发选择要求完整12run与0/50/100/150验证，重新从原ID/字节评分、重算摘要、核检查点身份，再按原合同三seed平均选择共同LR/步。确认复核开发算术与选中checkpoint绑定，测前写绑定文件，之后才解析确认题评分；零步别名合并基座。选择候选不等于部署批准，不用确认结果重选。

## 首轮真实执行

c31d67启动test_public_pipeline_v1.py，9301eb退出0。目录results/public-pipeline-checks-v1保存执行前源码、配置、12条子命令及stdout/stderr；六个训练进程分别为full/lora连续3、prefix1、恢复2，共12次真实optimizer更新、192次backward、192样例呈现、5128有效目标。16份checkpoint、16验证点、112逐题记录、448生成前向；随机Qwen22720基础参数、LoRA8192参数。

每个方法的11类逻辑字段、四个验证摘要及下一批一致；冻结基座不变、共享head保持、LoRA只存A/B、恢复优化器不别名修改输入checkpoint对象均通过。路径、产物SHA、耗时、恢复祖先不要求相同。本地save_pretrained/from_pretrained使用真实随机小模型，logits逐位相同，未加载固定预训练权重。

17个错误输入拒绝包括缺rank/world、错LR/矩数量/形状、order摘要、计数/验证时间线、外部SHA/partial后缀/缺marker、fixture冒充公开研究、缺权重以及选模绑定/缺run/重复run/partialrun。合成12格数字核共同条件、门槛优先、并列次序、三seed保留、零步基座合并、无合格候选；这些数字不是训练日志或模型成绩。已有目录拒绝、三个CLI help、训练与确认CPU门的退出码也实际核对。所有训练结束，无待poll进程。

## 针对确认内循环的补充

复读发现首轮只覆盖确认的CPU拒绝，未实际执行候选逐个评分与四格汇总内循环；同时其加载/评分阶段缺资源事件，准备失败没有单独文件。保留首轮完整源码后，仅修改public_confirm_v1，将候选评分抽为score_candidates，补充阶段耗时、CUDA峰值接口和故障记录，将准备异常单列。没有重跑训练矩阵，也没有更改选模算法或训练引擎。

e3d2a0执行test_public_confirmation_v1.py退出0，stdout/stderr在capability-project-public-pipeline-intake-v1。results/public-confirmation-checks-v1再次保留执行前源，加载已有full0/full3/lora3三个状态，实际21题、84生成前向、21 teacher-forced，六组旧题四格独立布尔算式复核通过，四别名只推理三模型。一次故意loader失败留在injected-failure，完成模型为空、更新0。此次没有新训练，也不迁移/恢复首轮训练身份；公开CUDA入口的前置门仍保留。

最终版本与首轮源码的差异仅为确认入口；其他共同模块、fixture与选模代码保持首轮执行字节。两轮结果分别绑定自己的源码，不把旧closure伪装成所有最新文件的重跑。b5db4a完整读新说明和确认审计；ff91e7实际调用最终public_io核现有准备数据及当前源/runtime身份通过，未做模型推理。

## 说明、来源与边界

PUBLIC-RESEARCH-v1.md给出单/多GPU、部分停止/恢复、全部12条件、选择/确认命令和数据角色。FP32参数/梯度/Adam是数组下界；18个全量正步checkpoint数组128746782720B，约128.75GB，非磁盘/显存实测。加载阶段另计；确认内循环实际资源字段已接入，CPU检查峰值为null，不生成假GPU耗时或成本。

主README与前置说明更新了入口状态，修改前字节在本接收目录留存。原CPU结果与公开前置验收不覆盖。历史HANDOFF首实际LF之后插入，标记后的12558B保持SHA 1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2；课程头插与实现日志追加，旧1607不改。

本轮早期Context7查询用于定位PyTorch2.9.1的DDP/no_sync与序列化说明；返回中夹有main片段，只作定位，不给新增固定源码全文阅读信用。主要实现承接上一轮已锁定的Transformers4.57.3源与本地模块，实际小模型API调用如上。本轮没有新论文或Datawhale逐篇通读、独立代理审阅、依赖安装、tokenizer/预训练权重下载、完整Qwen前向、真实CUDA/BF16/NCCL、多rank恢复、公开研究1800更新、云费或公开站。无站点build/browser。

下一步应将已有原创CPU结果、公开研究设计与边界合成完整项目报告，完成1708正文、推导、练习答案、互动、原创读者包和正式站验收；不以再跑本轮矩阵替代。之后1709—1710、家族专题、原文/Datawhale与完整首版公开范围保持。B完整听核沿用用户确认，短窗/词时间/TTS分项和历史Inter/大chunk仍另核。持续私有备份，完整目标未完成。
