# Lab74 唯一参考运行与保存记录

2026-09-21。根任务已完整审读源码、作者记录与独立静态审查；源码先在 `f835a27` 私有备份，正式章初版/静态审与root记录再在 `6b54cb9721afdaead4b80a77988b790606394a59` 推送，远端 main 与本地完全一致。此后没有更改生成源码/输入，才执行一次既定 run。

## 实际入口与范围

```text
.venv/Scripts/python.exe -B -X utf8 labs/74-tensor-context-parallel/run_lab.py run --output labs/74-tensor-context-parallel/results/reference-v1
```

退出0。Python3.12.10、PyTorch2.8.0+cpu、CPU float64、Torch单线程。报告开始/结束UTC为 `2026-09-20T16:58:47.333275+00:00` 与 `2026-09-20T16:58:49.947075+00:00`，当地日期为9月21日。这些是保存时间戳，不作为算子速度或性能基准。

五条路径各1F/1B，attempted=completed：MLP dense、TP、TP+SP，attention dense、CP；共5F5B、2次autograd、3次解析反向。显式候选 sqrt5、erf32、exp42，均attempted=completed；0优化器、随机抽样、差分、分布式worker、真实通信、计时运行。没有失败、预热、追加fixture或重跑。

## 保存成绩

七组检查全部passed，details依次24/303/78/138/49/16/3，共611条；207个全坐标数值对全部通过。MLP两候选142项最大绝对误差 `2.220446049250313e-16`，CP65项最大绝对误差 `5.551115123125783e-17`；采用事前的 `1e-12 + 1e-10*abs(reference)` 容差，没有结果后调阈值。

MLP参照L=`0.5132453269009875`，TP和TP+SP均=`0.5132453269009873`；attention参照L=`-0.07382064624415918`，CP=`-0.07382064624415917`。这些是线性探针目标，不是交叉熵或训练质量指标。根任务读取报告完成状态、环境、全部路径调用、各检查组和比较摘要，并提取SP bias及CP mask/概率/归还梯度查看；独立结果审读另在进行，不提前写为完成。

原始四文件未改：

| 文件 | 字节 | SHA256 |
|---|---:|---|
| input.json | 5832 | `3ff7b4feed10a82b4ed22ed110b0ce9b1939688868fa3a88cef1ae09e6cf8f01` |
| manifest.json | 2357 | `2448cb4c485dfbfb5070dbf00d8613dacdc1bea294d3b1c8d2b0003a47f3f4c3` |
| progress.json | 186743 | `02279ca7891051587353d8d7ebb401f49486477239c53add71c10a55e9e65455` |
| report.json | 186743 | `02279ca7891051587353d8d7ebb401f49486477239c53add71c10a55e9e65455` |

随后只运行一次只读verify：cwd为 `C:/Users/___________`，解释器、脚本和结果均用绝对路径。退出0，`readonly_identity_and_saved_structure`，0Torch导入、0F/B/autograd/special。它核保存身份和结构，不再次求解机制，不替代正在进行的独立结果审查。

没有真实TP/SP/CP后端或通信/内存/速度结论；LayerNorm、dropout、随机流、任意shape/mask、混合精度、DP+CP权重同步及容错均未扩成已验收。未来网站构建/浏览器检查也不计作新数值实验。

## 独立结果审查接收

root已全文读取 `training-systems-tensor-parallel-results-independent-review.md`（11027 B，SHA256 `f467b3d2924a770338bd915690fac45e92f7e31cbfea709f184b022988834f3c`）。其只读核对四产物和11来源、207对实际数组/坐标/误差/容差、TP/SP切片/部分和、CP全局mask与dKV归还及远端质量，无阻塞。没有第二次矩阵/非线性/反向或verify。无需重跑。

原始结果与本记录初版已在 `b47dc5e4307d93a85721441f63bb54bd46ffd14a` 私有push并远端核同；此追加与正式正文结果解读、网站验收另批备份。源/输入/四产物始终不改，README允许补结果说明。
