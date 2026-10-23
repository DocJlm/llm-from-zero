# Lab140：因果选块、严格CSR与索引器梯度

2026-10-23，父b00063e9，本批有实际实现与核验进展，Goal保持active。正式仍305内容+7导航；本批完成便携实验及候选更新，没有网站构建/浏览器/正式集成。

## 固定接口的新证据

MSA提交80434d7的interface.py78743B与sparse_index_utils.py16500B已取SHA。后者411行全文读；前者2011行仅读1–301、600–767、1221–1330共579行，不算全文件/完整CUDA内核审阅。详[定点阅读](../sparse-block-lab-v1/interface-reading.md)。

实际forward分页合同同时需要cu_q/cu_k/page_table，解决前批adapter疑点；旧CuTe README互斥说明、paged轴序、页大小整除和FP16输入支持描述均与该固定代码不符。采用实际[num_pages,Hkv,page_size,D]、page=block、BF16/FP8输入。CPU仅抽取已读两个元数据validator一正四负，未导入CUDA模块或调用kernel。原始快照不提交。

## 原创实验

`labs/140-sparse-blocks`实现512世界、24–96修订记录、320/96/96按world划分，compact/offset视图共1024请求，最长203token，原创128词表，目标4token含值与证据。构建及13类损坏校验通过；两视图改变前缀偏移、保留顺序与答案，不声称格式OOD或1024独立世界。

标准库参考实现因果maxpool/TopK、当前块占名额、block-major/batch次序CSR、严格JSON快照与恢复、教师逐头条件概率平均、LSE加权合并。27几何场景、1152次数值对照最大误差4.440892098500626e-15，2次KL有限差分，9种损坏状态拒绝。四次运行分别为v1/v2/两次包外，各范围同而v2增加严格类型校验，不把4608次总调用当成4608个不同场景。

程序控制27,648请求遍历3块大小×3预算×3方法×1024视图，全部记录。测试96世界、Bk4/k2，动态程序compact79/96、offset96/96；完整控制均96/96。程序使用明确键匹配与新旧排序，分数不是学习模型分数；跨块丢值的反例保留。三次实际程序运行总82,944控制行，唯一组合仍27,648。

## 微型模型与恢复

原创decoder97280参数、2层/64宽/4Q2KV/head16/FFN128/dropout.1；完整矩阵加mask只检数学，不作为稀疏加速实现。训练集前4世界8请求，不读取dev/test做优化。LM索引梯度为None；detach后KL只有4个索引投影非零；错误无detach分支确有骨干梯度。

batch/microbatch全局分母梯度误差8.326672684688674e-17；全选=dense logits，未来变动不影响前缀，padding一致。3更新跨1步warmup与2步稀疏；在第1/2步保存内存快照并重放，随机batch/dropout、LR、损失与最终参数SHA一致。8类损坏检查拒绝。单次20前向/14反向/6更新调用（含重放），v1/v2/v3及两次包外共100/70/30，最长连续3更新，0完整训练/生成/GPU。没有权重文件分发。

## 修正、包外验证与交付

审查发现v1允许False冒充CSR的0行身份、请求世界SHA缺格式检查。v1源码4份保存在本批source-v1；独立回归实际确认v1接受、v2拒绝。更严验证不改变合法数据/数学结果，新的data-check-v2/reference-v2/model-check-v2及最终model-check-v3保留真实执行。旧结果未覆盖。首次暂存空白检查失败后，当前worlds文件只移除末尾多余空行；旧源码快照字节保留，v2包及model-v3/第二次包外执行另有记录。

README8节6答案，training-design完整8节CPU至8GPU、数据/损失/四支训练/质量/计时/恢复/失败边界。完整200步3seed、自由生成、GPUkernel与DDP仍设计，不新增为整书强制昂贵实跑门槛。新版[模型候选](../sparse-block-lab-v1/model-candidate.md)与[带读候选](../sparse-block-lab-v1/paper-candidate.md)各8节6答案，连接Lab140并纠正采用接口说明。

ZIP为`research/sparse-block-lab-v1/lab140-sparse-blocks-v2.zip`，**645414B、31成员，SHA256 6217f93fb9d09224d810173964360acfa84ba5a052999b21e8a13e98770a1e83**。实际解包到中文空格路径，构建数据/校验/参考/控制/预算/模型六命令各退出0，15输出逐字节同最终参考；覆盖现有目录被拒绝且原文件不变。最终v2及旧v1的证据与stdout/stderr都保留；两个版本各六命令/15文件同字节。

临时目录`.references/lab140-external-run`的PowerShell递归删除被自动审批审查拒绝，原文原因仅“blocked by policy”，进程未启动。该忽略目录保持原位，第二次运行的`.references/lab140-external-run-v2`也保留且未请求删除；没有换壳、移动或其他方式绕过拒绝，不影响包外验证结果。

本批0新依赖/费用/代理/完整外部论文阅读/Datawhale信用。B音频用户确认沿用。下一步将M3/MSA与Lab140接正式模型/带读/实验页、原创交互与下载，完成必要网站本地验收，再继续其余MiniMax、多模态、其他家族/Datawhale及整书验收公开。944旧缓存（739+前批205）与57Lab139按SHA保护，维护首LF/12558B尾/日志前缀/非MiniMax对象字节保护；私有push不当公开验收。
