# 编号 1 与 6 在哪一步打平

2026-12-29。沿[三份生成课件](../reading/greedy-rounding-20261229.md)检查[第 505 课](../../docs/zh-cn/course/05-text-language/sampling.md#greedy-rounding)和[第 1408 课](../../docs/zh-cn/course/14-evaluation-reliability/calibrating-confidence.md#calibration-rounding)。只增加课内练习，原第五编下载包保持不变。

## 怎样识别是原本同分，还是保存时才打平

[CPU 复算](greedy-rounding-20261229.py)先从 Git 读取当前压缩包，在内存核 Lab23 的脚本与作者工作区文件一致。该实验原有的 23 个检查都通过。默认贪心结果仍为编号 1、3、4、6。下面是两组另外指定的输入。

- 保留“学”和 EOS，给其中之一 $1/1024$ 的优势，也测原本同分。温度为 1 或 4，概率最后存成 FP16 或 FP32。标准库先算，再按相应格式舍入。用 PyTorch 2.9.1 CPU 单线程另算七项，五项屏蔽，逐个核对编号、概率以及最大阈值保留集合。共 12 种组合，4 种原本同分，另有两种保存后才打平，其中一种使首个最大项改变。对照把分数先转为 FP32 再算概率，这 12 组都保留按分数选出的编号。另测两项分数为 1 和 $1+2^{-12}$ 时，在保存输入分数时就丢掉了差值，之后升精度无法恢复。
- 只替换 Lab23 第一行，给 EOS 的优势设为 $2^{-56}$，再次跑真实贪心分支。标准库算出的两项概率均为 0.5，程序直接按分数选 EOS。对这行做实验的阈值式 top-k，取 $k=1$ 则两项都留下。复原函数后原输出逐项一致。这个极小分差只用于检查选择顺序，不能将该例的发生频率外推到真实模型。

[网页数值实现](../../docs/.vitepress/theme/utils/greedy-rounding.mjs)只处理题目给定的三行分数。FP16 只用 0.5 左右最近的两个可表示值及它们与 0.5 的中点。FP32 用 Math.fround。两条路径各自的值与[CPU 记录](greedy-rounding-20261229.json)逐项比较。没有训练模型或量 GPU 速度。

## 页面与搜索

[组件和采样测试](../../tests/greedy-rounding.test.mjs)连同原采样测试共 6 项通过。按旧组件的温度、top-k、top-p 与滑轨步长枚举 7,500 组，选中的候选均符合其四位小数显示区间。用站点 Markdown 渲染器与搜索用渲染器分别检查两节正文、双向锚点和公式。

[定向站点](greedy-rounding-20261229-site.py)只构建两课，保留原路径与主题样式。直接从第 1408 课提取标准库代码运行，输出与正文表中两行对应。用[浏览器脚本](greedy-rounding-20261229-site.js)在 320、390、768、1280 像素宽度下，分别检查 17 像素浅色和 22 像素深色。触屏与键盘共 96 个组合，检查选中状态、分数、保存值、两处决定、说明和页面宽度。四种宽度均完成往返跳转和折叠答案操作。检查 8 张截图的摘要，另人工查看 320 两种字号、768 深色和 1280 浅色。截图与临时站点已释放，[回执](greedy-rounding-20261229-site.json)只保留结果与摘要。没有重建本次修订后的整站索引或独立读者历史。

在按需检出的项目根目录执行以下命令，最后一个参数为 Playwright CLI 入口脚本。

```powershell
python -B -X utf8 labs/23-language-generation/check_examples.py
python -I -B -X utf8 research/first-edition-review/greedy-rounding-20261229.py
node --test tests/greedy-rounding.test.mjs tests/sampling.test.mjs
python -B -X utf8 research/first-edition-review/greedy-rounding-20261229-site.py $cli
```
