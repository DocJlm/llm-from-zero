# Roofline研究交接

2026-09-20。有限研究完成，可以用于第十二编；没有撰写正式章节，也没有运行任何硬件benchmark、模型、训练、CUDA或profiler。

## 可直接采用的产物

- `training-systems-roofline-reading.md`：逐页真实阅读台账、访问失败及版本边界。
- `training-systems-roofline-notes.md`：F/Q的层次、P/B口径、min屋顶与max时间下界、经验带宽与理论界、现代GPU外推边界、原文疑点。
- `training-systems-roofline-teaching-design.md`：三个原创纸面算例。分别说明算力翻倍不必抬高带宽屋顶、矩阵复用潜力、平均强度掩盖串行阶段。所有数值都是条件手算，不是设备实测。
- `training-systems-roofline-acquisition.json`：59项上游文件/提取/渲染身份，含获取但未阅读全文的材料标记；`.references/`仅缓存，不提交。
- `research/training-systems-roofline-freeze.py`与同前缀`freeze.json`：6个研究产物与59项参考缓存的字节/SHA校验。JSON不计自身，避免循环身份。

## 实际阅读完成范围

1. **主文全文**：Williams/Waterman/Patterson，2009年4月CACM 52(4)，印刷65—76页，物理12页。文本、全部全页图像、图1—5（含图3六子图）、表1—4全部读完。PDF SHA `dd65155bb67e0d2102393e12b13839a2c553ccd851b12c5aaa18883907cd70f0`。
2. **早期作者附录**：Berkeley UCB/EECS-2008-134，2008-10-17，物理12—16页（印刷10—14）含A.1—A.3及图A1—A6，文本与全页图全部读完；封面/许可两页TXT已读。不是整本16页再次通读。PDF SHA `c92f852eed1070b140302114339271dc1a4d6d665814ac9000be6ce06a7d6bcb`。
3. **现代官方限定小节**：CUDA Best Practices 13.4 §9.2及其三个子节/ECC脚注；Nsight Compute v2026.3.1 §2.9及两个子节、两图。HTML完整获取不登记整手册通读。

2009在线supplement未能获取，早期附录不声称与它同版。这一来源缺口明确保留，不妨碍直接由已读正式p66—67、p74—75支持课程的运算强度、屋顶/存储层核心讲解。另有10页Berkeley作者稿只用于版本定位，没有阅读全文，不作技术证据。无需为此扩张到其他性能模型或重读全部引用文献。

## 交给写作者的三项判断

第一，核心公式应写成“在指定P、B上界和字节口径下”的性能上界与乐观时间下界；把微基准持续速率作经验roof时另加条件。第二，显存容量、模型文件字节和跨层流量Q分开；缓存复用会改变Q，层次变了I也可能变。第三，远离roof不能只凭点位诊断唯一瓶颈，更不能从2009四种kernel外推出当前LLM训练时长。

有两类原文数字不宜原样用作新手精确算例：CACM表4 Sun FFT行的计算/带宽/OI不能闭合；2008附录A.1.3依赖链`max`式与同段前提冲突。notes给具体页和手算证据，保留原文，不猜测勘误。课程重点仍应讲清楚原理。

## 复核入口

```powershell
.venv/Scripts/python.exe -B -X utf8 research/training-systems-roofline-freeze.py
```

该命令只核6研究产物和59缓存的身份，不复现任何性能。若在没有`.references/`的备份克隆检查，可以加`--products-only`，输出会明确只核研究产物，不能将它当作源缓存已复核。创建freeze的`--write`拒绝覆盖已有清单。

实际工具范围只有HTTP获取、已有Python PDF提取/Poppler渲染、HTML小节提取、图像查看、文献与算例纸面核对、身份校验和本包写入。没有执行论文程序或任何NVIDIA示例。没有使用云资源、下载模型、安装CUDA、修改docs/labs/课程设计或操作Git。
