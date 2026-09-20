# 第四编407–409：分批、损失与优化的局部验收

日期2026-09-19。根代理负责。范围仅为407–409、lab15和新统计图；全书未完成，没有公开发布。

## 正文与可运行实验

全文审读三篇及18份练习答案，并读完lab15主程序、27组检查、README、独立验证器和阅读笔记。407一次工具输出中间截断后，补读185–255行，不把截断输出算已读。核对数据合批/末批、随机生成器、交叉熵两类标签及其权重分母、BCE稳定性、序列mask、SGD动量、Adam与AdamW、学习率更新时机和梯度累积。

实际运行 `research/reading/torch-optimization-validate.py` 通过：14个独立正文代码块、27组行为检查；以独立算式核对14次指定更新、12行优化器探针、4种回归安排、5个调度器步和9类损失。指定梯度探针不是训练曲线。正式report/CSV没有覆盖，依赖没有变动。

增加 `plot-batch-averages.py`，读取正式报告、核对SHA及四条记录的平方误差，分别计算每条等权和两批均值等权时的贡献，再绘制PNG/SVG。图中最后一条占1/2而前三条各占1/6的情况只是错误统计规则，没有训练更新。完整图与网页图均实际查看。补充多标签分类不要求现实中的标签独立；README运行输出放在已忽略的 `labs/runs/`。

## 构建与浏览器

本批初始构建14.90秒，最终15.22秒，均53篇正文+7导航；元数据、关联路径和先修图通过。既有20组JavaScript检查在本轮DeepSeek构建前已通过，之后只改正文、README和图，不把未再次执行写成新一次运行。超过500kB的chunk提示仍在。调用一次不存在的 `docs:build` 脚本失败，读取package.json后使用实际 `npm run build`，后者成功。

预览分别用4177和4178端口；重建前关闭旧进程。两次启动均先检查首页，最终首页749字、2张样式表、宽390、无错误覆盖层，实际截图查看。先从首页进入课程目录再到407，通过页尾到408和409。最终390×844下展开所有解答，407/408/409有6/7/6个details（408多一个深入框），10/45/65个KaTeX表达式，错误和超宽展示公式均为0，文档宽均390。

初次408形状变换公式379px/可用342px，已拆为两行；标题改为“损失函数：分数、标签与平均分母”，前置链接同步。409表格401px/容器342px，实际ArrowRight后scrollLeft=40。Ctrl+K搜索“累积的权重”，点击唯一结果到第4题锚点，再真实点击summary，解答open=true。

407新图点击打开Viewer，八个控制标签为中文，放大后图宽386.09px，实际截图确认；Escape关闭后容器宽0。中途用不存在的 `.viewer-show` 类检测得到false，未据此断言图片未打开，改以实际显示和关闭后几何尺寸核对。手机深色和1280×850桌面均实际查看。最终console/errors无输出。浏览器与preview进程89458、49349已关闭。

## 实际查看的截图

- torch-optimization-home.png、torch-optimization-home-final.png
- torch-optimization-407-mobile.png、torch-optimization-407-figure.png
- torch-optimization-408-mobile.png、torch-optimization-408-mobile-final.png
- torch-optimization-409-mobile.png、torch-optimization-409-table.png
- torch-optimization-409-search-answer.png
- torch-optimization-407-viewer.png、torch-optimization-407-dark.png、torch-optimization-407-desktop.png

本批没有重测全站旧交互，也没有在GPU或多worker条件下测试。前50篇加本批3篇，累计53篇完成逐批局部验收；这不是完整首版验收。410–411和lab16继续制作，其余正文与资料阅读仍在进行。
