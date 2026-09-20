# 803/804 与 Lab37 冻结交接

日期：2026-09-20。作者侧正文、CPU程序、检查和研究记录完成，交由root整合/独立审校；此后本代理不再修改本批文件，除非收到具体修正任务。未运行共享网站构建、浏览器或部署，没有修改旧包、参考快照或依赖。

## 待集成两页

| 草稿 | 目标文档路径 | ID / order |
| --- | --- | --- |
| `research/reading/data-mixture-packing-drafts/data-mixtures.md` | `docs/zh-cn/course/08-data-pretraining/data-mixtures.md` | course-data-mixtures / 803 |
| `research/reading/data-mixture-packing-drafts/sequence-packing.md` | `docs/zh-cn/course/08-data-pretraining/sequence-packing.md` | course-sequence-packing / 804 |

803先修802；804先修803、504、因果注意力章，相关ID和真实内链已检查。各6个details答案，5段独立Python例子全部实际运行。无图片占位、新实验网页占位或缺失课程链接。主文代码入口为 `labs/37-data-mixture-packing/mixture_packing.py`，README给固定CPU环境、全部命令/输入/输出/排错。

## 实验与正式结果

Lab路径 `labs/37-data-mixture-packing/`。全部九篇材料、配置和采样种子于首次运行前确定，没有训练模型或为贴近配比换seed。完整源文件列表/大小/SHA见同前缀 `delivery-sha256.json`。

关键SHA：

- 主程序 `mixture_packing.py`：`3a7e2f4f6a03b6dd7edffcf1fe9f1bf13db7543a10b6a6d517f56f8000c47d94`
- 正式 `outputs/cpu-float64-20260920/report.json`：`7b4bb6b4f5810d7b3a63e7291e649c7c4be04967eb84fbb82d0aa310932f2a7a`
- 原创语料 `corpus.json`：`b2b43567476329ac8d8586ec0aa7e821ae029ed94ba99681cb00b9923f3b4ddc`
- 预先配置 `config.json`：`7e0300a9347d8684964820e717714a98b08e1ab3116a61935fabdac37cf7570e`

正式环境Python3.12.10/Torch2.8.0+cpu/单线程/float64；NumPy不参与此Lab。词表104、隐藏8、窗口48、手工公式参数2240，无dropout、优化器或训练轨迹。

三域原有有效目标位置37/72/85。三方案各256目标，实际分别45/112/99、139/57/60、84/47/125。每方案保留256行事件及第77目标后的JSON状态；连续256与真实磁盘77+179恢复事件/最终状态一致。故意漏游标/漏RNG均改变序列。固定12完整文档抽样的期望与固定256目标下的长期预算参考已区分。

三篇packing有效目标43，输入槽位48（2内部EOS→BOS忽略、3PAD忽略）；独立padding为60槽位。对齐文档位置后，块因果与独立logits差1.11e-16；不reset位置差0.293668。普通因果下后篇logits扰动0.169769、后篇loss对前篇输入向量最大梯度0.010493，块因果两者0。loss总和/43为4.66188521679385；正确目标加权梯度差1.73e-17，错误microbatch均值差0.0182403。完整数组与参数梯度均在report中，适合root直接复核或另绘图。

`verify_saved.py` 不导入主程序：独立从原文重建词表/事件、核对磁盘状态、按行选合法key计算attention、直接logsumexp CE以及独立逐篇梯度，另外复算扰动/输入依赖与不reset反例。共享PyTorch自动微分，明确未声称另一框架实现反传。

## 可复验命令

仓库根目录，使用现有固定环境；默认命令不改正式输出：

```text
.venv/Scripts/python.exe -X utf8 labs/37-data-mixture-packing/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/37-data-mixture-packing/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/reading/data-mixture-packing-verify.py
node research/reading/data-mixture-packing-math-check.mjs
```

作者记录：21组有针对性检查、5段独立正文代码、全部内链/metadata核验通过；108处KaTeX数学静态解析通过（80353，80455）。末检将几处长式分行，代码和实验输出不变，随后重新解析公式；排版仍待root浏览器确认。

`data-mixture-packing-validation.json`保留实际stdout和独立report SHA；`math-validation.json`保留静态公式结果。12答案的details计数只是结构核验；作者已逐题人工核算，具体推算见sources.md，不把“12容器”当成脚本证明答案正确。

## 资料范围与尚未做的事

`data-mixture-packing-reading.jsonl`有5条明确partial记录；源响应与固定MDX SHA在source-identities.json。Smol复读具体数据混合/文档mask/loader段，沿用本人此前全文文字通读，不虚增全文计数。Python/PyTorch只记所用接口/安装小节，响应SHA获取不等于全文阅读，未再存原始网页或修改旧快照。

本批没有训练Lab34污染候选，没有真实质量/泛化评估、GPU速度、融合算子、多worker预取/多卡恢复，未声称找到最佳配比。803/804只完成第八编的混合与打包部分；805/806及之后不在本批制作范围。网站集成、移动端/桌面显示、搜索/导航和最终发布仍由root处理，本交接不标记整书goal完成。
