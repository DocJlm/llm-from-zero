# PagedAttention / Orca 原文研究交接

2026-09-21，作者 `/root/olmo_lab_review`。本批已完成限定的两篇原文研究，停止新增资料与写入；不是1304/1305正式章节、不是现代引擎API核查、不是模型或缓存实验。

## 完成范围

- PagedAttention/vLLM [2309.06180v1](https://arxiv.org/pdf/2309.06180v1)：16物理页/印刷1–16全部正文、脚注、参考文献，16份逐页TXT和16张PNG实际读完；Fig1–19、Table1、Eq1–4全部看。无附录，也无单列伪代码。原PDF1459631B，SHA `55b3b324d779a67c59dac2519445e3b07c14e6ff5c656fadb47a3d7b5997469e`。
- Orca [OSDI22官方PDF](https://www.usenix.org/system/files/osdi22-yu.pdf)：19物理页，包括1页会议封面与印刷521–538；19份TXT和19张PNG全部实际读完，含Fig1–11、Table1、Algorithm1全部28行、脚注与参考1–67。无附录。原PDF3906936B，SHA `b8038438ad8ff99bb131c1a6e16f7df10cf2f962aeb1bf4f1c00cc37e70658ca`。
- 官方USENIX入口只读题名/作者/正文/BibTeX/PDF链接，固定HTML；未读视频、slides或框架仓库。下载/渲染没有冒充阅读，分阶段实读页码见reading。
- 完整读取本项目curriculum-inference；rg只用于排重/定位，未把所有命中教程算新通读。Lab43 KV/GQA/RoPE仅继承已有范围，0重跑。

## 供后续写作采用的要点

中文notes约24KB，分13节；从缓存空间与本轮接纳两个问题出发，记录块映射/有效尾槽、共享引用/COW/beam、抢占恢复、Orca非Attention按token组批/请求内Attention边界、Algorithm1槽预留与在途批、控制/数据平面，以及实验分母和例外。§12只有一个≤3请求fixture轮廓，未计算块时间线、未固定新预算或生成结果。

必须保留的三个实验边界：

1. PagedAttention采用的Orca baseline是vLLM作者自行实现，buddy allocator及Oracle/Pow2/Max是其假设，不是原始Orca完整源码实测。Orca论文实际按每请求最大总token数预留，包含输入，不能写成没有预留。
2. PagedAttention normalized latency取逐请求比值的均值；Orca Fig10取中位数，Fig11同质负载又不做长度归一化。两篇的ms/token都不是直接TTFT/ITL，硬件/模型/负载也不能跨论文直接拼比。
3. Orca没有实际GPT-3检查点或输入文本，长度和到达合成、强制不出EOS；36.9倍只对应175B/16张A10040GB、190ms归一化中位延迟横截面。Paged单Attention kernel可慢20–26%，容量/组批仍改善端到端吞吐。都不是本项目实测或生成质量证据。

原文疑点已留维护记录：Paged p5 Eq4的全1向量在exp内部，130dpi全页与240dpi裁切均可见；采用从完整softmax重排的正确式，正文不必成为勘误清单。p13重算与swap的20%措辞有歧义，不采用绝对比值。Orca Fig9/10的orca标记参数含义不同，需避免128输入长度与max batch混读。没有为这些问题生成数值实验。

## 实际工具和检查范围

只做HTTP获取、PDF元数据/文本提取/PNG渲染、文字/图像阅读、标准库文件/JSON/SHA和页清单核对。两次pdftotext定位失败均发生在提取前，随后用已安装pypdf/Poppler完成；警告和处理保存在acquisition。正文/算法未执行。

来源清单76项缓存：2PDF、1官方HTML、35逐页TXT、35逐页PNG、2合并TXT、1公式高清裁切。原3份获取文件SHA重核一致；逐页16+19的TXT/PNG文件名覆盖完整。每页“已读”来自实际工具输出阅读，身份检查只证明字节和页覆盖，不冒称自动证明理解。

最终freeze仅绑定本批6个交付文件（本handoff也计入）和76个忽略缓存文件，共82项，排除自身以避免循环。sources另记录root-owned curriculum当次身份作上下文，不将它纳入本子任务冻结。acquisition.json的acquired_not_read是获取时的历史状态；最终实际完成状态在reading与sources，不回填为获取时已读。

0模型、0仿真、0KV/调度机制执行、0权重、0GPU、0benchmark、0新实验；未运行论文上游程序或新旧Lab，也未操作Git/docs/catalog。原缓存不提交，交付研究记录可以私有备份。两篇全文无剩余待读页；现代API、代码/服务实现、实际fixture与性能验证留root后续分配，本批不扩展。

## 交付身份

| 文件（均在research/reading） | 字节 | SHA-256 |
| --- | ---: | --- |
| `inference-cache-scheduling-acquisition.json` | 1531 | `0a2f50bde3b83d7f15aab80c5082fac7a755022897f316830bac2e50d2cd6828` |
| `inference-cache-scheduling-acquisition.md` | 2864 | `c3e6f77ed1c5f7e6a2cc65725eda6074b353f8f5e51b7b0dc0ede42971a36bc5` |
| `inference-cache-scheduling-reading.md` | 11607 | `aa6b922102523ae5de9ad84b2f1fd717822e4d42677bf34f6069655c6c0b5ebc` |
| `inference-cache-scheduling-notes.md` | 24003 | `b7ab7f0fa7ab301413489c6ca4d99ad62ee85e3538a3416abd5e380227db0de6` |
| `inference-cache-scheduling-sources.json` | 37293 | `a8c25f4a371eacbea7d1327fdab492ce7ad6e71c267b7ac16ce4e53ac2f0cf5e` |

本handoff与上述文件的固定身份、所有缓存身份见同前缀freeze.json；最终清单实际逐项核验后再向root发送其SHA。
