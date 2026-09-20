# 第六编601/602与Attention交互验收

2026-09-19，root。本次新增两篇正文（序列模型、因果注意力）、Lab25和一个前端交互。累计77篇正文、7导航；只是本批完成，不代表整书或公开发布条件已满足。

## 内容及实验

root逐篇完整阅读两稿、12题详解、Lab25主程序/全部检查/README、作者原始资料笔记及交接。移入 `docs/zh-cn/course/06-transformer/`。没有把协作者通读的Attention论文15页算成root自己的通读；来源范围仍见 `reading/attention-primary.md`。

CPU实际复验22检查通过；两段正文Python分别独立执行，输出见 `reading/attention-snippet-validation.json`。新写 `research/verify-attention.py`，将18组不同长度、QK宽度、V宽度和因果开关与本地PyTorch2.8 CPU float64 SDPA独立比较，误差在1e-12内；自动微分对未来输入的导数与作者有限差分相差小于1e-9；两维RNN含初始状态与两种权重存储方向的独立对照误差3.33e-16。结果 `reading/attention-root-validation.json`。这不包含训练、GPU内核测速、权重下载或真实语言能力评测。

新增 `AttentionLab.vue`、`utils/attention.mjs` 和3项有独立闭式/依赖性质的JS检查；全套27项JS通过。演示固定三输入、单位QK投影、V=diag(2,4)，提供因果/无掩码/上游混入未来三种模式与未来行改动、查询选择，不接模型或服务。全6种模式/输入组合数学通过，UI实际操作范围如下。

## 实际浏览器检查

- 初次构建18.32秒；390×844两页无整页横向溢出、无KaTeX错误。发现601一条、602四条公式内容需横向滚动，随后改为对齐断行/分开投影矩阵/缩小权重矩阵。
- 两页12个练习答案实际逐个滚入视口并点击，DOM确认每页6个open；实验额外表示折叠也实际打开。601文末相关入口实际进入602，URL确认。
- 交互默认第1行 `[0.660477,2.679046]`；勾选未来改动后因果输出不变。切为无mask，输出从 `[1.197776,3.208897]` 变为 `[0.844830,2.462859]`；上游泄漏模式从 `[2,7.217719]` 到 `[20,-16]`。与CPU报告一致。
- 键盘focus查询select、ArrowDown/Enter切第2行，改动后的因果输出为 `[20,-20]`；深色模式清晰，焦点可见。该模式第2行允许读取当前位置，文字有解释。四舍五入为零的极小权重与确被挡住有独立文字区分。
- 断行后最终构建18.00秒，新端口4190重新启动预览且首先检查首页。601的81处、602的86处KaTeX渲染无错误，390宽度下所有展示公式均无内容溢出。正文投影数学没改算法。
- Ctrl+K输入“有掩码，仍然可能学到错误任务”，实际结果唯一命中该小节，点击后URL锚点及正文位置核实。桌面1440×1000完整演示布局可读；最后console/errors为空。

截图在 `research/qa/`，已逐张查看：`attention-mobile-causal.png`、`attention-mobile-leak.png`、`attention-mobile-keyboard-dark.png`、`attention-search-anchor.png`、`sequence-models-math-mobile-final.png`、`attention-desktop-final.png`。`sequence-models-mobile.png`为初次页顶记录，不作为断行后证据。

预览4189、4190与浏览器均已关闭。构建保留已有大chunk提示，未出现构建/渲染错误。没有进行全站所有历史页面的重复验收或公开发布。
