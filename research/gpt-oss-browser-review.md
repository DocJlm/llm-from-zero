# gpt-oss三篇与Lab26局部验收

2026-09-19开始，2026-09-20完成，root。三篇移入models/papers/labs的gpt-oss.md；只覆盖2025开放权重分支，不表示整个GPT家族或本书已完成。最终与603/604一起构建为82篇正文、7导航。

## 人工审读和来源边界

root完整审读三篇及18份解答、Lab26主程序/检查/README/SOURCE-NOTES、作者阅读和验证材料；全文读固定提交torch/model.py与weights.py，另读Triton Cache 121–157及TokenGenerator 471–535行、模型卡物理28页全文。模型卡35页全文和21个图页由协作者完成，范围详见reading/gpt-oss-primary.md；不冒称root另行通读了全篇。

重点确认：专家矩阵MXFP4与其余BF16的存储不同；总参数与active口径不同；sink有分母质量但值为零；128窗口含当前位置；Harmony角色/结束符依固定模板；原参考Triton缓存为所有层预分配完整长度，滚动局部缓存只是另列理论条件。SWE-bench四次均值的说明属于o3/o4-mini内部脚手架，未推广为所有模型的统一协议。

## 实际计算

root复跑gpt-oss-lab-verify.py：18项检查、7个正文Python块、2个模型逐矩阵参数账、4量化案例7块的Fraction最近值/MSE复算、4个sink及3个窗口案例通过。验证记录reading/gpt-oss-lab-validation.json，正文块实际stdout存其中。

另写research/verify-gpt-oss-root.py，对固定上游解码器输入合成数组：256种打包字节×3尺度指数，共768块24,576个值，含负零符号，与原创解码器一致；18组sink/长度/窗口计算与原始PyTorch函数比较，最大误差2.22e−16。结果reading/gpt-oss-root-validation.json。这是CPU float64算术，不是官方量化器训练、模型生成或GPU部署。

Lab主程序SHA256为35a8fc868fb0ea7d3067777d2049aa3aa952e17bdc36372aad762eb555776a82；正式report为3f82b1a5a800d48d5fe62610c5bc741747beb43dfbbb5fcb56fa678ae7514368。作者冻结清单保留原草稿路径及SHA作为历史记录；root仅给Lab正文一条宽数值公式分行，没有修改算法或正式算术输出。

## 网站操作

- 初次80篇构建18.58秒通过；390×844检查model/paper/lab分别15、6、26处数学，无KaTeX错误。Lab一条八数值公式需要横滚，后改成两行。
- 三页18个练习实际逐个滚入视口并点击，DOM各确认6个open。模型文末实际进入paper，paper文末实际进入lab，URL确认。
- 加603/604后82篇构建18.89秒；Lab公式已无内容溢出。Ctrl+K检索“补齐会改变每个逻辑值”，唯一结果实际点击进入该Lab小节，URL与正文位置核实。
- 桌面1440×1000深色检查模型结构表、公式、页内目录与侧栏。页面宽度390时无整页横向溢出。
- 603/604两条公式再调整后的最终82篇构建19.10秒。4193预览首先检查首页；Lab26处数学仍无错误和公式溢出。最终console/errors为空。

已逐张查看research/qa中的gpt-oss-model-mobile.png、gpt-oss-paper-mobile.png、gpt-oss-lab-mobile.png、gpt-oss-search-anchor.png、gpt-oss-model-desktop-dark.png、gpt-oss-fp4-mobile-final.png。gpt-oss-lab-math-mobile-final.png只显示编码小节开头，不能作修正公式的截图证据；实际公式证据为fp4-mobile-final。

27项既有JS检查通过。预览4191、4192、4193和浏览器已关闭。构建仍有既有chunk大小提示，没有构建或运行错误；没有重做全部旧页面验收，没有公开发布。
