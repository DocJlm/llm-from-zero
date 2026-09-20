# 缓存与请求调度：固定原件获取

2026-09-21，限定研究 PagedAttention/vLLM 2309.06180v1 与 Orca OSDI22。获取不算阅读全文；实际逐页进度另见 reading。

已完整读取 `research/curriculum-inference.md`，本批服务于1304/1305及1311的实验口径。用 rg 检索论文ID/题名命中以往Datawhale解释、Llama3引用和资料入口，未发现这两篇原文的完整逐页记录。只核相关条目的用途，未把命中所有教程重新通读。Lab43只按课程安排继承已核KV/GQA/RoPE范围，本批没有重新运行或改写其记录。

原件均保存在忽略缓存 `.references/inference-cache-scheduling/`，不提交。原始URL、字节、SHA、获取时刻见 acquisition.json。两份PDF身份为：

| 固定原件 | 实际PDF页数 | 字节 | SHA-256 |
| --- | ---: | ---: | --- |
| [PagedAttention v1](https://arxiv.org/pdf/2309.06180v1)，页侧标注2023-09-12 | 16 | 1459631 | `55b3b324d779a67c59dac2519445e3b07c14e6ff5c656fadb47a3d7b5997469e` |
| [Orca官方OSDI22 PDF](https://www.usenix.org/system/files/osdi22-yu.pdf) | 19，含1页会议封面，论文印刷521–538 | 3906936 | `b8038438ad8ff99bb131c1a6e16f7df10cf2f962aeb1bf4f1c00cc37e70658ca` |

Orca PDF从[USENIX官方论文页](https://www.usenix.org/conference/osdi22/presentation/yu)的PDF链接定位，题名/作者/会议/印刷页与原件一致；该入口HTML另存38596B，SHA `18fae11fee6ddc2b43f43e4e9407fee547bb5d07fc26c6c2c7eddccc8e26d556`。读取官方页正文/BibTeX及链接，未阅读演讲视频或幻灯片。

## 提取及渲染

使用已安装的 bundled Python/pypdf 提取每页 layout 文本，用 bundled Poppler `pdftoppm` 以130dpi渲染全部35个物理页；各纸分别保存 `page-001.txt/png` 等，完整提取文本也保留。所有派生产物随后逐项列入 sources。采用PDF技能作只读原件核读，没有生成或修改PDF。

最初两次提取调用失败：先尝试 PATH 上的 pdftotext，随后尝试猜定的bundled绝对路径，两次均因该程序不存在而在任何页面提取前报WinError2。实际盘点发现bundle只有pdfinfo/pdftoppm，改用已有pypdf后完成提取与渲染，无新增安装。已建空目录复用，没有覆盖旧原件或旧页面。

提取有 rotated-text 不完整提示；Poppler提示缺少Symbol/ArialUnicode显示字体。正文必须同时核PNG，不能把TXT顺序/缺字符当作原论文结论。已看前3页的公式与Fig1/2显示可读；后续每页实际视觉核查范围在reading记录，若有无法识别的符号另行高分辨率或官方PDF定点核对，不假称提取无缺陷。

本次不获取框架代码，不执行论文程序、模型、缓存/调度仿真、训练、GPU、权重下载或benchmark。允许的后续fixture只写≤3请求轮廓，不生成block时间线或新数值成绩。
