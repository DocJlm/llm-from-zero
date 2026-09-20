# 1204/1205 接入差异独立复核

2026-09-20。结论：本次接入差异未引入数学、数值或采集来源含义的错误。只核候选→正式差异与1204图的数据关系；不重复两章全文审查，不代表网站或视觉验收。

## 实际范围与身份

使用标准库生成并读完两组文本diff；全文读 `research/draw-training-profiler.py` 1–57行；静态解析SVG的标签、尺寸与六条柱形路径；从固定补采report只读T4 update及五个直接子事件并核其文件SHA。未运行绘图脚本，未导入Matplotlib/Torch、读取.pt、调用模型、训练或新测量；没有看PNG、浏览器、桌面或移动端。

| 对象 | 字节数 | SHA-256 |
| --- | ---: | --- |
| 1204候选 `research/reading/training-systems-profiler-course-candidate.md` | 42,580 | `08d5b9bf699c6704b5ac1e92877d47e1bd7f1b00bc821b396af6f29fe559b0c0` |
| 1204正式 `docs/zh-cn/course/12-training-systems/training-profiling.md` | 43,117 | `cbf3adaf3aecf101f1c027bee133da91c9dcbac4abb8f9408f5aa1ee5829882e` |
| 1205候选 `research/reading/training-systems-precision-course-candidate.md` | 37,710 | `71e82ea65bf25e730007609cfd3e38111f2c556b5b3410ec0ca3fa0ec2faa850` |
| 1205正式 `docs/zh-cn/course/12-training-systems/training-precision.md` | 38,841 | `dd742d369fe0a998b1b6b444d35a50e9252e75c5449b571ba8bd7719ffd15c38` |
| 绘图脚本 `research/draw-training-profiler.py` | 3,201 | `ab2360509bdeebd2784ee0fd43e23d31b5438a6cde248bf6c25e6711a598adc0` |
| SVG `docs/public/images/training-systems/profiler-t4-intervals.svg` | 66,046 | `1ce2edb6c9e219f2f309bb353202ba42797ca1aff047693ba9cf5e4535a74a5c` |

## 1204 两处公式及文字

正式163–170行将求和下标的英文直接子事件描述改成`\mathcal C(e)`，并紧接定义为事件e的直接子事件集合；仍对每个直接子事件的total求和，没有扩大为所有后代、跨线程事件或累计调用次数。self=total−直接子total的含义不变。

真实T4例把“直接子区间合计”和“update的self”分别命名为A与S，定义先于显示公式。加数仍是85.919、1169.355、185.341、1960.728、1129.346us，合计4530.689；S仍为4597.704−4530.689=67.015us。缩短标签和换行没有改变单位、等号关系或舍入精度。

其余文字差异为移除维护注释、把两输入改称主要比较两种长度、限定正常新运行产物，并就近说明reference-v1保留首跑失败而原生trace在trace-recovery-v1。这与前次候选审查反馈一致；未把补采trace归回首跑，也未改原20条普通计时或34更新/408目标的成本解释。

## 图的原始数值与限定

脚本12–19行只从 `labs/67-training-profiling/results/trace-recovery-v1/report.json` 取数，读取前锁定SHA `4b5afd7680331bd71e18df8ede6c2188f6ee97ee817aa6d16264bf63057bd387`。本次实际重读该report为3,849,950 B，SHA相同。脚本选T4事件1，并沿父行cpu_child_indices取五个直接子；20–21行核名称和顺序。没有随机数、时间采样或模型调用。

本次读到的六条起止如下，单位us：

| index / 名称 | start | end | 换算时长/ms |
| --- | ---: | ---: | ---: |
| 1 / update | 416.870 | 5014.574 | 4.597704 |
| 2 / zero_grad | 421.971 | 507.890 | 0.085919 |
| 4 / forward | 511.691 | 1681.046 | 1.169355 |
| 417 / loss | 1690.148 | 1875.489 | 0.185341 |
| 486 / backward | 1882.290 | 3843.018 | 1.960728 |
| 1340 / optimizer | 3853.721 | 4983.067 | 1.129346 |

五个子事件均指向父索引1、thread=1、node=-1、非异步，区间位于父内部且互不重叠。脚本33–35行将横向起点设为`(start−parent.start)/1000`、长度设为`(end−start)/1000`；没有用total和self混作两种柱长。

SVG静态标签依次为4.598、0.086、1.169、0.185、1.961、1.129，与上述时长的三位小数一致；坐标轴明确相对update起点/毫秒。六条柱形路径与脚本的六行顺序一致。此处未做像素渲染或视觉布局判定。

新增正文、alt和SVG页脚均说明这是独立补采CPU诊断，含采集开销，不是普通更新速度；self是直接子区间前后及之间空档合计，不是一块独立连续区域。没有将该图包装成首跑时间线、GPU结果或新的性能实验。

## 1205 继承关闭结论

正式页SHA与 `training-systems-precision-course-review.md` 关闭时完全一致。此次diff只确认C1的FP32主权重、C2的固定次正规数间距、C3的前后finite检查/缓存标志说明及固定CUDA来源条目，均属已经核闭的改动；另移除维护注释。没有额外公式、代码或六题变化，不重复原文/接口审计或AST执行。

两章候选保持原身份。无新增问题或运行请求；网站渲染、图的视觉效果及桌面/移动端验收仍由根代理负责。本记录封版。
