# Lab122公开模型前置实现接收

2026-10-21，父7a8055c147bbd6dff0ec512b113e0a980c11a9d8，Goal active。上一轮progress：CPU148更新、1120生成及审计已私有同步。685e58确认干净树、当前断点和已有环境。本轮推进公开模型输入/LoRA/更新分母的必要前置实现，不是完整研究训练入口或1708正式验收。

## 版本与源材料

实际环境为Transformers4.57.3/tokenizers0.22.1/Torch2.9.1+cpu，未检测到PEFT。公开依赖草案4.57.1/PEFT0.17.1改为现有4.57.3与原创LoRA；最初contract不改，补充合同记录变化，发生在任何公开预训练效果评分前。数据/模型提交/seed/LR/rank/alpha/模块/预算保持，但实现环境变更，不能混作相同实验。没有依赖安装。

1ef42a获取8份11709195B小来源，其中实际tokenizer11422654B/SHA aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4；config等为原固定提交副本，另有v4.57.3模板/模型源码。全部.references忽略。9138b2实际读模板编码/控制符与Qwen forward/loss指定段，primary-v1记录定位；没有新论文/Datawhale全文信用。139cb4及最终核对确认三个已安装源码文件与固定tag原件字节一致，不据此声称全文读过所有源码。

2a3968初次一行探针只发生字符串解析错误，未运行tokenizer；2b0213成功核固定前缀与EOS/换行。0ab3c9仅构造随机小Qwen核导入；没有预训练权重下载、加载或真实模型效果输出。

## 输入、词表与标签

public_protocol_v1.py固定四文件身份，local_files_only/trust_remote_code=False。全部1680题先核非思考生成前缀是完成对话的精确token前缀，去掉im_end之后的一个换行，只对答案与im_end监督，忽略角色/空think前缀；外部只shift一次，不给model传labels再shift。协议token嵌入消息、空答案、超长整条拒绝。

原BPE151643、附加后151669、输出151936，267输出位置无词条映射。ByteVocabulary逆ByteLevel回原字节，严格UTF-8；新增协议/未映射ID原样留存，不通过skip_special_tokens或替换字符修饰。非法ID/UTF-8仅构造边界检查，不是假装模型真实生成。

75fcd6/b468e3首轮九检查/准备/独立重建/已有目录拒绝退出0/0/0/1；b85831读9 tests/OK和两空stderr。1680题新800/200/200与旧320/80/80，全部逐题对上独立字面模板/标签；独立程序不用生产协议函数，仍复用tokenizers后端。最长输入137、提示127。新训练完整一遍7976正文+800EOS=8776目标，三遍26328是预算，不是已训练呈现。

## 算式与真实检查范围

public_model_v1.py实现普通Linear低秩增量，完整meta模型核596049920唯一参数、共享embedding对象、196模块、5046272 LoRA参数；没有分配完整权重值或完整模型forward。实际22720参数随机小Qwen核零B函数相同、A首梯度零/B非零、冻结参数无梯度、单进程全局分母，adapter8192参数。public_steps_v1.py提供固定全局16题分片、有效目标归一化、DDP平均修正与no_sync范围、全局乱序游标。

首轮九检查含35次构造输入backward，无optimizer.step；其中两模拟rank目标恰好19/19，不能单独证明不等rank计数场景。4f66d5另构造20/16、全局36目标，5次backward，正确权重聚合最大误差5.960464478e-08，错误局部均值平均差0.02822694927。均为单CPU进程模拟，无真实NCCL/DDP/CUDA，没有修改生产算法或重跑旧CPU参考。

## 真实修正与当前清单

初稿补充合同有scientific_conditions_changed:false这个过宽标签。55e500保留原JSON后，改成明确的数据/模型提交/超参不变、软件环境变化与非PEFT格式。v2实际prepare、independent和已有目录拒绝退出0/0/1；八个payload与v1逐字节相同，唯一manifest差异为补充合同源SHA。数值算法/超参没有变，九检查保留原执行，不声称重新跑过。

当前tokenized manifest `d0c014a7bec1f7bc6cc8e24e660c0fb983f5ea7b8a478f155d5165ddfcac4f90`，路径results/public-foundations-v2/prepared。旧合同snapshot兑现v1 before-execution原身份，所有旧运行保留。72243c完整作者读回三核心源码，139cb4完整读PUBLIC-FOUNDATIONS；README更新并保存旧字节。不是新的独立代理审阅。

## 直接下一步

使用当前v2清单与三个核心模块，实现public_train/evaluate/select的完整单/多GPU研究入口。必须包含各rank初始化与身份检查、真正的DDP no_sync和全局目标分母、rank0非DDP验证/其他rank同步、每rank RNG及共同model/Adam/order/history完整恢复、失败留档和资源记录；模型权重只读用户另行准备的本地固定文件。

开发选择按初始合同两方法各两LR×三seed、0/50/100/150步，先检查旧任务/不足判断门槛，再选共同LR/step；无合格候选不进确认，0步不算参数更新收益。确认前冻结权重、数据、代码与选择历史。大权重/研究运行使用已有忽略路径labs/data/downloads与labs/runs；小证据另导出。不要以重复本批分词/meta或CPU148步/1120生成为替代。完整预训练加载、GPU通信与研究效果均未实际执行，不默认下载权重或产生云GPU费用。

之后综合项目报告、完整1708正文/推导/练习答案/交互/读者包及正式站验收。正式仍260+7，无1708占位、build/browser/新代理/费用/公开站，所有命令终止无待poll。1709—1710/家族/原文/Datawhale/全书完整公开保持；B听核沿用，短窗/词时间/TTS/Inter/大chunk另核，首LF/历史12558B/课程前缀/日志追加/旧1607保持，持续私有同步。
