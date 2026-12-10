# 三项深入数学内容进入第三编

[第 303 节](../../docs/zh-cn/course/03-math-ml/dot-products-linear-maps.md#one-projection)让读者把四对计数压成单轴坐标，再加回均值恢复原数。协方差的两个特征值为 4、1，第一轴保留 80% 方差。对换单位及共线输入也分别核了右奇异向量的投影、重构、平方误差和秩。

[第 305 节](../../docs/zh-cn/course/03-math-ml/random-variables-and-distributions.md#predict-next-card)从 1101 四次观测区分 MLE、MAP 和后验预测，说明均匀先验与连续预测两次的变化。已在解压目录的脚本上重跑 93 组精确积分。

[第 314 节](../../docs/zh-cn/course/03-math-ml/regularization-and-early-stopping.md#six-times-em)从六次用时手算行责任度、M 步更新与最优性条件。带上界、不加权重上界和相同初值的默认最终观测对数似然分别约为 −9.617、−9.560、−15.362。另以单步模式检查均值与方差更新，以普通密度求和独立核对最后一轮的责任度和似然。四张卡的约束子问题乘子为 5/2。[讲义核查与选读范围](../reading/third-math-extensions-20261210.md)

三项选修共用[深入练习包](../../docs/public/labs/math-deeper/math-deeper-v1.zip)，基础六实验仍有原包。新包 11,327 字节，八个成员，在独立临时目录解压后运行，包含 README、许可与来源说明。PCA 使用 NumPy 2.5.2；另外两项仅需标准库。[包内实跑](deeper-math-pack.json)

普通站点以 `90b5c16ab` 构建，618 项测试通过。509 个目录页面里新增 111 处公式，分别为 32、27、52。480 条全文查询跑完全量与按需对照，四个新增问句均首位命中。四个页面可以直接下载新包，现用 ZIP 共 150 个。320、390、1280 像素模拟视口中分别搜索三节，展开答案并核三档字号，27 组测量包含公式边界与整页宽度。三个视口从第 314 节按键下载的字节与包内回放的输入相同。构建保留大分块提示。[测试](deeper-math-test.json) · [成品与浏览器记录](deeper-math-render.json)
