# Seed空间：原创CPU伴随包

本包用Python标准库运行18组有限核查：三个报告的498个选定数值复算，深度/射线、尺度、点集覆盖、薄面漏采样、材质/光照歧义，以及与网页交互对应的45个相机、45个重建和12个AUC例子。它不加载上游模型或权重，不是Seed3D或DA3复现。

在本目录执行（Python3.10或更新版本）：

```bash
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

输出目录必须是新路径，已有目录会被拒绝。不要用`python -O`关闭断言。完成后保留整个目录，包含逐项结果、日志、摘要和来源/输出校验值。随包的`reference-run`是实际标准库参考运行记录。

`verify_saved.py`核对成员集合、来源和输出hash，再将所有字段与固定参考答案比较；它不会重新运行核查模块来掩盖旧结果。布尔与整数、重复键、额外字段、NaN/Infinity和溢出数字均按严格规则处理。若源文件已经修改，旧结果应当拒绝验证，需另开输出目录重新运行；这些hash提供完整性检查，不是防恶意重签的数字签名。

`numeric-anchors.json`每节注明报告、PDF页和表格位置；已读原文的范围与来源摘要见SOURCES.md。包内不带PDF、上游源码、网页图片、模型权重或数据集。`spatial_math.py`是原创标准库算式，网页JavaScript另有实现并做同案例核对。

DESIGN.md给B1深度/ray学习、B2粗到细几何、B3部件/关节的完整增量实验方案，以及C独立验收、D资源和恢复。B/C/D新增训练/数据入口尚未实现或执行；不要把方案里的目录名当作可调用命令。旧Lab154/155的代码、数据与失败结果保持原样。

正式页面：Seed空间家族、Seed3D1.0、Seed3D2.0、Depth Anything 3。网页下载包可离开本仓库独立运行；解压后先执行`python -B verify_saved.py reference-run`再自行新开运行目录。
