# Lab97：一张图怎样成为一份可回查的张量

本实验使用原创4×3编号图、透明像素、灰度和调色板材料，逐步核文件、解码、方向、颜色、裁剪缩放及HWC→CHW。它不调用模型、网络图像服务或GPU。

本README记录输入制作阶段：已声明24份原创输入、44条路线（31条成功预期、13条拒绝预期），尚未实现预处理器。成功与拒绝都是作者事先定义的预期，不是已经取得的运行成绩。后续实际实现和运行记录另写IMPLEMENTATION.md，冻结后保留本文件原字节。

输入规格在source-specs.json；cases.json仅含路线；expectations.json包含事先给定的完整RGB表、坐标矩阵和归一化有理数预期。source-files.json记录素材编码所得原文件身份；input-freeze.json在全部输入核对后生成。上游快照不随本实验分发，来源范围在SOURCES.md。

44条路线覆盖三种文件身份对照、EXIF2–8及忽略方向、灰度/调色板、白底/黑底/丢alpha、裁剪/五种几何路线、nearest/bilinear、通道与归一化参数、明确失败。完整合同见CONTRACT.md；制作设计见`../../research/reading/multimodal-image-input-lab-design.md`。

默认CPU环境只需要Pillow12.3.0和NumPy2.3.5。requirements-win-cpu.lock.txt用于CPython3.13 Windows x64的具体wheel及SHA；requirements.txt只固定两个版本，不是所有平台锁文件。不要从PNG压缩字节数或这个小数组实验推测真实模型显存、视觉token数或能力。
