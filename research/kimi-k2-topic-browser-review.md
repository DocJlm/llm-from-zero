# Kimi K2专题验收记录

2026-09-20，root实际执行。三稿及18题已全文审读，Lab33生产/运行/24项检查源码全文读完，作者19文件冻结SHA核验通过。旧K2与Linear147冻结文件仍一致。

`verify-kimi-k2-topic-root.py`用另外15组矩形SVD标量多项式与Gram迭代对照；32个QK分数用标量投影及复数旋转复算，最大差0；阈值17的整表缩放最大差3.55e-15。三结果策略在非初始点用独立Python有限差分，梯度最大差2.54e-11。24项测试复验、外部cwd重跑与正式report完整对象一致、新输出拒覆盖并保留原字节通过。记录`kimi-k2-topic-root-independent-validation.json`。无K2权重/完整训练/GPU/API执行。

正式路径为models/papers/labs下的kimi-k2.md。集成时删除一句与读者无关的维护说明；手机发现资源账公式宽414px、容器342px，已仅在docs分为两行。作者冻结稿和实验不改。

初次99篇构建21.71秒；同时加入801/802后最终101篇＋7导航构建21.77秒。没有JS改动，不重复宣称新的JS测试运行；最近一次27项通过结果保留。

预览4202/4203，先开首页。390×844下模型50、带读65、实验39，共154处数学无KaTeX错误；展开全部18题后确认，仅上述一条公式需调整，调整后实验页全部显示公式无溢出。文档宽度390。模型→带读→实验的related入口实际点击成功。全文搜索“旧统计”实际点到实验五，搜索关闭，锚点距顶123.546875px。

7张截图均实际查看：`screenshots/kimi-k2-{model-answers-mobile,paper-answers-mobile,lab-answers-mobile,memory-mobile,memory-dark-mobile,model-desktop,search-mobile}.png`。暗色手机、1440×1000桌面、答案与来源链接布局可读。4203最终console/errors为空。浏览器与两个预览进程均关闭。

这里只验收这三篇及Lab33，不代表Kimi全部演进或全书首版完成。未发布。
