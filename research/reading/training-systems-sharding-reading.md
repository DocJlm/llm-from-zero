# 1211 一手资料实际阅读台账

2026-09-20。ZeRO v3 全文和固定 FSDP2 教程正文/内嵌代码/三幅图已读完；以下固定源码采用范围也已完成。研究与设计均不含模型/通信执行。

## ZeRO v3：完整24页

官方原文 `https://arxiv.org/pdf/1910.02054v3`，2020-05-13。缓存 `.references/training-systems-sharding/zero-1910.02054v3.pdf`，779206 B，SHA256 `c531734c7d9ee647fda9b4f0e1a6abd6d58ad34e862bc945451b09032be3167e`。

逐页读完1–24页文字，并逐张查看对应整页PNG；正文、脚注、图1–8、表1–10、参考文献及末尾AE配置表均包含。pypdf layout提取提示rotated text可能缺失，未仅凭提取文本判断完整。Poppler渲染提示两个字体回退，实际整页中的采用图表可读。没有运行论文或DeepSpeed代码。

| 页 | 实际阅读与教学观察 |
|---|---|
| 1 | 标题、摘要、引入、脚注；可容纳trillion是分析前景，大规模结果有硬件/实现条件 |
| 2 | 模型状态与residual states分账；三个阶段累计分片；4x/8x是特定dtype/Adam假设下的大DP度极限 |
| 3 | 图1与全文；K=12含FP32 master和两份统计，不能与只有两个moment混算；阶段表不是运行峰值 |
| 4 | 图2、全文及batch脚注；比较MP范围不同；实际实现为Pos+g加ZeRO-R，不是三个阶段均有实测 |
| 5 | 图3和全文；超线性结果伴随可用batch增大；stage3仍为当时实现计划，不能称已完成1T训练 |
| 6 | 相关工作全文；ZeRO-R此处可卸载的是激活checkpoint，不将后来产品选项倒写进原算法 |
| 7 | 相关工作/优化器/混合精度状态账全文；Adam逐参数统计不能换成Adafactor式粗统计 |
| 8 | 16Psi、激活、临时buffer、碎片全文及脚注；激活规模与重算33%均有模型/调度近似，不作通用常数 |
| 9 | DP时序与ZeRO-R洞察全文；参数按层使用，激活分片另有机制，不是stage3自动附带 |
| 10 | 5.1/5.2全文；owner仅更新其optimizer与参数，更新后AG；RS后保留本地更新所需梯度 |
| 11 | 表1、5.3/5.4全文；16Psi/P是理想模型状态账，不能推出含激活和临时内存的任务可运行 |
| 12 | 第6节全文；激活按MP组分片再按需AG、固定融合buffer、长短生命周期碎片分别说明 |
| 13 | 表2、7.1全文；理论与实际可运行容量有差；2Psi通信写法需与有限P及单向/双向口径对齐 |
| 14 | 7.2及第8节开头全文；stage3两次参数AG加梯度RS，1.5x是所述通信模型，不是运行时间比 |
| 15 | 第8/9节全文；增batch减少固定训练量所需DP通信不等于每step参数载荷下降；能存下与时间可承受分开 |
| 16 | 图4–8逐图及第10节引入；offload在60B上可变慢，在170B上可使其能运行；均为原文特定结果 |
| 17 | 10.1–10.3全文；400 V100/25 DGX-2、当时Megatron基线和形状；不把硬件描述当当前单链路规格 |
| 18 | 表3、10.4/10.5全文和脚注；C1–C5区分状态分片与激活优化；cached memory不是活张量之和 |
| 19 | 表4、10.6、结语全文；历史时点/模型配置范围与本书采用机制分开 |
| 20 | 致谢、参考文献1–11全文；未将目录计为外链全文 |
| 21 | 参考文献12–25全文；未追加旁支下载 |
| 22 | 参考文献26及整页，确认没有遗漏正文 |
| 23 | AE表5–8所有行列/caption；rank、MP、batch、head数有变化；部分附录Figure编号与正文不对应 |
| 24 | AE表9–10及说明全文；每GPU而非聚合性能、基线GPU数部分不同，不能说相同配置对照 |

留意表4的40B/60B hidden size与表5不一致，AE表7–10部分caption沿用旧Figure编号，图5横轴与10.6迭代数文字也不同。本书本轮只采用状态/调度机制和有条件的历史定位，不从不一致处补造配置或性能曲线。

## 固定FSDP2教程：全文和三幅图

来源 `https://github.com/pytorch/tutorials/blob/b5637fab3b5a7a0d5687ca8c865b9045428e03f0/intermediate_source/FSDP_tutorial.rst`，官方提交2025-07-24；缓存 `tutorial-b5637fa/FSDP_tutorial.rst`，22151 B，SHA256 `7649e3c6a357e86cf64244c4042723cd6778577112f2ce76de6e77db9698b02b`。

全文1–411行均读完：1–40机制；42–95自底向上分组/DTensor/optimizer；98–163隐式显式预取及完整循环；166–211精度；215–231裁剪；234–326两种state dict转换和全部代码；329–411完整迁移说明。所有命令与代码只读，未运行；外链未自动计已读，float8/NF4等旁支未展开。

| 同commit图文件 | SHA256 | 实际观察 |
|---|---|---|
| fsdp_workflow.png | `47b8a1a89b5cbd9199493ae56841e4deff0b44372515121b4bfeecfa6160efd8` | 两rank本地计算、参数AG/梯度RS与offload虚线；root保留参数等例外须核API |
| fsdp_sharding.png | `8a5a008d9c91df3de55b84497dcf00c9b80ff0a421366c48c3c95f73cc3a4cd6` | 同坐标RS再AG能恢复all-reduce；训练时参数AG和梯度RS不是同一个张量 |
| fsdp_implicit.png | `afe1fd5b66f625d73a12a0de5d7d8665e5c6526fee9d6e566a6ed9c712fcedf5` | CPU提前排队与两CUDA stream给出可能重叠，不是任意CPU-bound任务自动达到的时间线 |

三图均实际逐图查看。教程273–281及315–323的save片段在rank判断外写文件，不可直接复制为多个rank写同一路径的可靠流程；所有rank须参加收集，指定writer才写全量文件。另需核默认root/non-root reshard不同、fully_shard并非DDP初始化广播等实际采用条件，不修写上游。

## 固定实现：主研究亲自读取范围

PyTorch2.8 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7`。行号按缓存原文件；下载全文件不等于全文阅读。前三项在 `pytorch-2.8/`，后面三项复用 `offload-checkpoint/torch/distributed/fsdp/_fully_shard/` 的同提交快照，不重复下载。

| 源文件 | 实际逐行读取范围 | 采用观察 |
|---|---|---|
| `_fully_shard.py`（本地名 `fully_shard.py`） | 1–250；253–457；503–540；607–668 | 完整主函数和公共合同；reshard/unshard、同步开关、反向保留/预取、梯度除数、handle与自定义forward注册；没有将其余方法计已读 |
| `_fsdp_init.py` | 133–242 | 管理模块/Parameter按身份去重、跳过已管理子组、设备迁移；普通调用不等于DDP的初值广播 |
| `_fsdp_state.py` | 140–203（其中153–201为完整lazy/root与共享状态方法） | 首次lazy init确定root，默认root取消forward后重分片；其余生命周期不称全文件已读 |
| `_fsdp_param.py` | 258–393；539–598；650–674 | dim0尾片padding、DTensor有效视图、共享位置赋同一个Parameter、切回分片/释放聚集存储；未亲自通读类的其余部分 |
| `_fsdp_param_group.py` | 243–510；712–740 | 完整unshard/wait/reshard及前后向钩子、归约和finalize；显式与隐式预取的buffer持有期；共享身份收集 |
| `_fsdp_collectives.py` | 164–661 | 连续完整读此段的参数输入、聚集、copy-out、归约、padding copy-in、dtype元数据及默认除数辅助函数；1–163未读。默认数学平均可由AVG或SUM配合前后缩放实现，不应把每种dtype/backend均写成同一ReduceOp |

一次合并输出在 `_fully_shard.py` 尾部被截断，随后对503–540和607–668单独补读；台账只计补读后实际看到的范围。没有用搜索命中摘要替代完整采用方法。

## 协作范围与继承

协作代理 `/root/kl_independent_review/fsdp2_offload_checkpoint` 完成 `training-systems-sharding-offload-checkpoint-notes.md`；主研究完整读其80行笔记，并亲自补读上表所列交叉源码。子记录的6源码/2官方文档条目实际范围、SHA与未读边界逐项保留。该笔记SHA256为 `2f8740f613ae27606cfa873c92d6f91d39fc70885793d209f66c851fa6166b13`。主研究没有把子代理的 `_fsdp_api.py` 全文、`state_dict.py` 1–1378、`_state_dict_utils.py` 选段、DCP和Module文档条目写成自己重新全文读原件。

据这些已读来源可采用CPU驻留与搬运/事件、全量与分片字典、tied身份及同步保存的合同；未读DCP planner/磁盘实现/异步保存、DTensor底层、任意跨组tied权重、FSDP1或DeepSpeed实现。完整FSDP2教程中链接的外部example脚本未下载/未读，教程内嵌代码全部已读，两者不混同。

当前0 Torch import、0张量/机制函数、0通信/worker、0模型/训练/计时。文字提取、页图渲染和文件SHA是资料读取，不是模型实验。
