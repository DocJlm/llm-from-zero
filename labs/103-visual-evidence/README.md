# Lab103：这句视觉回答依据哪张图、哪条事实

这是1607的原创小实验。先看红圆、文字卡和柱状图，在改颜色、改位置、挡住一部分、交换图序后重新回答同一道题。材料既有应该变化的答案，也有应该保持和应当未知的答案。

当前已完成**材料、请求投影、真实processor与有限答案评分**：31张原创PNG、90条注册任务、18个条件组、72条对照边。69个CPU合同检查、90请求保存读回、三分片评分CLI，以及23个真实processor/作者截取检查通过。这一批合同检查使用作者反例。另有 SmolVLM-256M 的完整 90 请求实测，16 和 64 两个生成上限分别保存原始 token 和评分，读者包可从第 1607 节下载。问题、作者答案与手算基线先于对应实现保存。详情见[作者复核](author-review-v1.md)、[合同](CONTRACT.md)、[运行方法](EVALUATION.md)和[模型实验协议](REAL_MODEL_PROTOCOL.md)。

## 先看材料

| 文件 | 用途 |
|---|---|
| [author-spec-v1.json](author-spec-v1.json) | 点阵字形、坐标、颜色、变换、题目和金标的事前规格 |
| [author-reference-v1.json](author-reference-v1.json) | 事前手算数量与常量预测参考 |
| [inputs-v1/assets.json](inputs-v1/assets.json) | 文件hash、解码像素hash、派生关系与可输入标记 |
| [inputs-v1/records.jsonl](inputs-v1/records.jsonl) | 90行带金标的维护记录，不能整行发给模型 |
| [inputs-v1/groups.json](inputs-v1/groups.json)、[edges.json](inputs-v1/edges.json) | 固定组成员和对照关系 |
| [inputs-v1/witnesses.json](inputs-v1/witnesses.json) | 五组遮挡前不同、遮挡后完全相同的作者见证 |
| [inputs-v1/review-sheets/S05.png](inputs-v1/review-sheets/S05.png) | 图表原件及变体示例；旁边S01—S06覆盖全部图片 |
| [material-check-v1.json](material-check-v1.json) | 真实离线材料检查结果，非模型输出 |
| [inputs-v1/freeze.json](inputs-v1/freeze.json) | 本批冻结身份清单 |

检查器使用Python和Pillow，实际运行环境Python3.13.7/Pillow12.0.0。默认不下载权重或字体、不请求模型API，不产生云GPU费用。在本目录还没有同名结果文件时，可从项目根目录运行：

```powershell
python -X utf8 labs/103-visual-evidence/check_materials.py --output labs/103-visual-evidence/material-check-local.json
```

它检查已有字节、像素、未知见证及作者参考，不重画素材。`build_inputs.py` 是首次制作过程的可审查代码；已有inputs-v1时会拒绝覆盖。制作不同版本需复制到新的实验版本目录并重新审查，不能删除已冻结输入后偷偷重建。

## 模型运行与章节接入

CPU→单卡→多卡的完整执行设计见模型实验协议；预训练生成、GPU性能和真实多卡属于可选待运行项，不因默认入口完成而宣称模型效果。[正式1607](https://github.com/DocJlm/llm-from-zero/blob/main/docs/zh-cn/course/16-multimodal/visual-evidence-evaluation.md)已含九节、六份完整练习和七组交互，通过作者审校及限定桌面/手机网页检查。现有分片合并是在CPU上检查作者文件，不是多GPU通信实测。这六个公开图形族只适合学习和受控诊断，不是自然照片/OCR的代表性测试集，不用于声称通用模型排名。

## 来源与许可

图像、点阵字形、题目与作者参考为本项目原创，随项目许可发布。没有复制HallusionBench图片或COCO图片。

- [CHAIR，EMNLP2018](https://aclanthology.org/D18-1437/)：对象提及与整段描述的分母区分。
- [POPE，EMNLP2023](https://aclanthology.org/2023.emnlp-main.20/)：指定对象存在问答与正负例设计。
- [HallusionBench，CVPR2024](https://openaccess.thecvf.com/content/CVPR2024/html/Guan_HallusionBench_An_Advanced_Diagnostic_Suite_for_Entangled_Language_Hallucination_and_CVPR_2024_paper.html)：相关条件和组级诊断。Lab103不是该数据集复现，未知政策和严格分母为本项目合同。

实际阅读及当前上游源码行为分别保存在 [HallusionBench阅读笔记](../../research/reading/multimodal-evidence-hallusionbench-v1.md) 和 [限定函数探针](../../research/evidence-hallusionbench-probe-v1/results/report.json)。该探针保留原BSD许可，不把上游文件放入本实验渲染/检查器中。
