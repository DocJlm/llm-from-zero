# Lab109：潜表示与条件图像生成

目前已固定原创图形输入、划分、评分合同、A层既有算例索引，以及B层四路线的完整实验设计。C开放实现复现、D多GPU与恢复规格仍在编写；模型训练和采样均未执行，也没有可执行的训练器。

配套章节目前是[1613候选正文](../../research/reading/multimodal-latent-image-course-candidate.md)，尚未接入正式课程。先读[原创材料规格](B_INPUTS_V1.md)和[既有算例范围](A_SCOPE_V1.md)。新材料是按整数规则画出的32×32图形，不是生成模型输出。

`b-inputs-v1.json`固定24个颜色/形状/位置条件、每条件16种几何与细线变体。6个完整条件组合留出；其余18条件每个12张训练、4张验证，共216/72/96张。验证集是已见条件下未见变体，组合留出集是未见的完整条件组合；二者分别报告。

`b_materials.py`只生成这些原创数组、逐图来源、供人工查看的联系表和评分器对照，不联网、不导入训练框架、不下载权重。需要生成自己的材料时，选择不存在的输出目录：

```powershell
python -X utf8 labs/109-latent-image-generation/b_materials.py --out labs/109-latent-image-generation/results/my-materials
```

依赖是NumPy与Pillow；执行前版本由实际报告记录。数组是uint8、NHWC，训练时再按规格转NCHW float32并映射到[-1,1]。联系表不能作为训练原件。评价模板全集位于独立的`evaluation-library.npy`，训练器只能读取`train.npy`与train记录，不得把评价模板或留出图送进训练。

首次材料生成已有保存结果：[11项检查报告](results/materials-first-v1/report.json)、[24条件联系表](results/materials-first-v1/contact.png)和[评分阈值](results/materials-first-v1/scorer-contract.json)。384张原图均从像素识别回原模板，384个错颜色请求和384个抹去细线反例按合同拒绝；最近模板对的中点、阈值内外和坏输入也已检查。供机器核对的15个产物保留，联系表只展示每条件的v00，并未人工逐张检查全部384图。

执行前合同里的`actual_results=null`保持原样，实际结果写在独立目录。没有模型质量、耗时或显存结果时，这些字段继续为空；不以材料检查代替完整实验运行。研究接收记录见[本批范围与下一步](../../research/reading/multimodal-latent-image-materials-v1.md)。

## B：四条路线的完整设计

[B_SPEC_V1.md](B_SPEC_V1.md)固定像素扩散、普通AE潜扩散、KL潜扩散和VQ潜扩散，给出网络、损失、缓存/尺度、条件丢弃、初始化与随机流、训练预算、采样、评价、恢复和资源记录。输入规格中“B未冻结”是其写成时状态，原文件保持；现在以这份B规格和[机器设计](b-design-v1.json)为准。

[163个作业](b-plan-v1.json)包含9个第一阶段训练、12个扩散训练及构建/缓存/重建/去噪/采样/恢复作业，全部not_started。计划主训练99000更新，另有280个恢复诊断更新；计划生成307200槽，不是已经产生这些模型图片。

[首次设计检查](results/b-design-first-v1/report.json)18项通过，核依赖无环、参数形状算表、预算/分母、调度和有限算术。[逐变量形状](b-layout-v1.json)中的五模型参数为449095、449355、449351、267523、268100；这些是算术，未构造完整模型。原像素输入的终点KL约0.00194337，潜路线仍须取得实际训练缓存后分别过门槛。

若要检查自己的设计副本，使用一个新目录：

```powershell
python -X utf8 labs/109-latent-image-generation/b_verify_design.py --out labs/109-latent-image-generation/results/my-b-design
```

此命令不会启动163个作业、导入Torch或重新生成384图。已有首轮直接读取。[B设计接收记录](../../research/reading/multimodal-latent-image-b-design-v1.md)保存实际检查、自审和下一步范围。
