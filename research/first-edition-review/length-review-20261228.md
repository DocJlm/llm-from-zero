# 同样的输入长度、不同的评分口径

以私有作者 `286773a70258c58658fae631707833ed9761decb` 为输入，复读三篇 Seed 与两篇混元带读、共 30 道自查题。下列材料只核列明的图表、脚本和接口。复用旧快照，不新增外部全文通读计数。上游文件没有打入教材。

## 模板里改了什么

[Seed-OSS](../../docs/zh-cn/papers/seed-oss.md)用同一条计数器问题做 17 个模板输入，其中包括未指定参数。以[固定模板](https://huggingface.co/ByteDance-Seed/Seed-OSS-36B-Instruct/blob/497f1dca95ebdec98e41d517b9f060ee753c902f/chat_template.jinja)和[固定生成脚本](https://github.com/ByteDance-Seed/seed-oss/blob/98e12be7c784c46ea98a4f816babb09965899ae0/inference/generate.py)为准。检查源文件散列，静态读取两个调用点的参数，并用本地真实分词器对照直接分词与模板渲染后再编码的 ID 序列。另在本地 hf 目录以离线模式执行正文片段。五个预算的长度依次为 25、99、113、113、115，512 与 513 的输入序列不相同。未加载发布权重或生成回答。[检查程序](seed-budgets-20261228.py)与[版本、长度及序列摘要](seed-budgets-20261228.json)还包含下两项复算。

[Seed1.5-Thinking](../../docs/zh-cn/papers/seed-thinking.md)回查[报告第 7 页](https://arxiv.org/pdf/2504.13914v3#page=7)原页和文字，核动态筛组、非对称裁剪与词元级损失的关系。用有理数完整枚举 2、4、8 次独立成败序列，各以 1/10、1/2、9/10 为假设成功率。相同生成份数下，留下的不同题数与留下的回答数可以呈相反趋势。未声称作者按 128 份预算采样或同题回答独立。

[Seed1.6 与 1.8](../../docs/zh-cn/papers/seed-adaptive.md)复查[模型卡第 7 页](https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/research/Seed-1.8-Modelcard.pdf#page=7)原图、列标题、表 4 的脚注和正文。以任务所在纵坐标选最右列，再按任务名从表下正文查数。通用搜索五行中三处相同，BrowseComp-zh 与 GAIA 分别相差 −2.8 和 +5.8。没有改变作者原始分数或猜测运行条件。

## 从平均值反推权重

[混元 A13B](../../docs/zh-cn/papers/hunyuan-a13b.md)按[报告表 6](https://arxiv.org/pdf/2609.27284v1#page=11)的实际栏序核第 11 页，另看表格原图区域。原表只到 128K。保留一位小数前，计算四档显示值的精确加权平均。[分数程序](length-averages-20261228.py)枚举每档 1 到 24 之间、和为 40 的整数方案，要求四行均严格落在显示值上下 0.05 的开区间，找到五种。未统计压在端点的组合。练习滑块还允许零份与其他总数，按正数四舍五入处理端点。两组示例只证明不能唯一反推权重。

[TurboS](../../docs/zh-cn/papers/hunyuan-turbos.md)核[固定报告](https://github.com/Tencent-Hunyuan/Hunyuan-TurboS/blob/870eadc2fd55b8426fbe7cef79bebc0e998552e8/Hunyuan-Turbos_Report.pdf)第 16 页表格原图区域与[对应的第 4.2.3 节](https://arxiv.org/pdf/2505.15431v3#page=16)。[两张表的计算记录](length-averages-20261228.json)分别保留原页、读数、精确比值与舍入边界。与 DeepSeek-R1 比较时，用两个显示均值反算约 52.8925%，所列最近一位舍入假设不能解释 52.8%。未推断作者的实际取整方式。与 Qwen3 的比例约 40.5411%，按一位可得 40.5%。输出数量不直接给出价格、质量或延迟。

## 交互和检索复核

[练习组件](../../docs/.vitepress/theme/components/RulerAverages.vue)和[计算实现](../../docs/.vitepress/theme/utils/ruler-averages.mjs)保留整数分子与权重和，最后再取一位。[单元测试](../../tests/ruler-averages.test.mjs)用整数复算所有给定搜索范围内的四行结果。seed-lab、seed-oss-lab、seed-adaptive-lab、state-budget、mode-boundaries、search-markdown、paper-links、ruler-averages 八份测试合计 42 项通过。

[单页预览](ruler-preview-20261228.py)只搭载这一篇带读、对应三个组件、书内 Markdown 配置和样式。初次用通用数学设置构建失败，改用原配置。下一次预览有缺失资源的控制台报错，补入站点图标后重跑通过。[浏览器检查](ruler-preview-20261228.js)按 320、390、768、1280 宽度和 17、22 两种字号检查几何与 44 像素操作高度。窄、宽两种屏幕分别执行触屏或键盘选择、四档全零、单档、滑动与恢复。22 组状态的显示和预期相同。[摘要](ruler-preview-20261228.json)留有控件尺寸、结果和两张截图的散列。

窄屏截图的顶部受默认主题浮条影响，另在同宽 1840 像素高视口居中查看，四根滑条和三个按钮的中心点均能命中。补查首次返回数组，与测试运行器要求的对象不符，改成对象后复核。临时项目、输出、截图已撤去。此次没有另建完整读者站，也没有更改部署状态。

[索引复算](length-review-20261228.mjs)沿用[上一轮](experiment-entries-20261228.md)的目录顺序。[改前](length-review-20261228-before.json)索引字节散列与上轮改后相同。[改后](length-review-20261228-after.json)从 9,704 节增至 9,710 节，目录顺序下共 191 片、212,135 个词项。普通渲染与检索渲染逐页核对标题、六道自查题计数及公式错误标记。560 个标题、92 个固定定位目标、前次累计 26 项和此次新增 6 项均为首位。97 个历史小节查询的命中量和首项不变。

另在 758 条既有查询中有 14 条命中量变化。只有“佳的”的第一条改变，由 Seed-ASR 切到 Seed1.8 的表格核对。新段落确有“五次中取最佳的说明”，该词此前有两处命中，现在为三处。它不在 92 项明确目的地中。保留变化，不把所有自由查询写成排名不变。

[原索引补查](length-review-20261228-versions.py)包含五页修改前后的散列关系，带 `--remaining` 可列 29 篇仍需追溯的带读。累计已查 33 篇带读、24 个实验页。此数仅针对原始未直接命中项。
