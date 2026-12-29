# 第 605、606 课的分母与分支

2026-12-29。起点是[两章的图与代码](../reading/llms-chapter-figures-20261229.md)。不改 Lab28 的模型和输入，另给课文加入可独立复算的对照。

[CPU 检查](decoder-calls-20261229.py)在 PyTorch 2.9.1+cpu 中从正文提取三段固定源码，经摘要核对后运行。程序还在本书原始 TinyDecoder 上记录模块的实际输出尺寸。两次前馈输出均为 2 × 4 × 8，词表投影输出为 2 × 4 × 7。训练模式和评估模式下，同一批输入的返回值相同。没有模型参数更新。另运行 Lab28 自带的 24 项检查，全部通过。

- [第 605 课](../../docs/zh-cn/course/06-transformer/residual-normalization-ffn.md#variance-divisor)先用同一输出检查两种分母，打印值为 0.999985 和 1.499978。另用标准库方差函数对未四舍五入的输出核对比例。再查全为 2 的行，默认初始仿射参数下输出全零。
- [第 606 课](../../docs/zh-cn/course/06-transformer/decoder-block.md#count-dropout-calls)按两轮各十种等可能结果枚举。一次、两次独立抽取、两次刻意用同一张保留名单的均值依次为 86、86、95。后者用来说明依赖关系，不能当作同一个 PyTorch 模块正常连续调用时的结果。
- 真实张量示例以 605 为种子，对十万个值运行一次与两次。归零 9,940 与 19,060 项，加残差后的均值 86.054 与 85.94。评估模式得到 86。用实际零计数反算均值，两次均对上。[原始回执](decoder-calls-20261229.json)针对指定版本和随机设置，不承诺不同实现得到逐项相同的掩码。

[定向浏览器核查](decoder-calls-20261229-site.py)使用[交互脚本](decoder-calls-20261229-site.js)在 320、390、768 和 1280 像素下检查两课，浅色 17 像素和深色 22 像素合计 16 种条件。核了公式、答案开关、往返跳转和代码内部横向滚动，页面及答案区没有横向溢出。临时目录已释放。[站点结果](decoder-calls-20261229-site.json)只覆盖这两页。另有[三项自动测试](../../tests/decoder-calls.test.mjs)对回代码片段、计数、普通与搜索渲染。没有用此结果替代全站或线上检查。

```powershell
python -B -X utf8 labs/28-transformer-block/check_examples.py
python -I -B -X utf8 research/first-edition-review/decoder-calls-20261229.py
node --test tests/decoder-calls.test.mjs
python -B -X utf8 research/first-edition-review/decoder-calls-20261229-site.py $cli
```

前两条需要实验的 CPU 环境。最后的 `$cli` 为 Playwright CLI 的 JS 入口。
