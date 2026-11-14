# Glimmer 的定位成绩按哪个坐标、哪次提交计分

固定七页评测说明。核看第 1、3、4、5、7 页的页图，以下记录限于列出的部分。第 1 页给出第三方分数来源的选择办法。第 3 页 OSWorld-Verified 按虚拟机最终状态评任务，虽也涉及点击，但得分对象与第 4 页 ScreenSpot-Pro 的静态图片落点不同。第 4 页的点可经过裁切和回投，最后看它是否落入原截图标注框。四次独立预测取平均；每次生成内部允许的定位细化不计成额外的最终答案。四次中哪怕有一次点中就记整题成功又是另一种统计量。[原说明第 3–4 页](https://research.meta.ai/static/muse-glimmer-methodology#page=3)

第 5 页的 OmniDocBench v1.5 说明区分数据版本与实现的评分规则。公式并入文本编辑距离，余下一项是表格；元素按匈牙利算法匹配。与采用独立公式分项或使用不同匹配器的结果对读，须保留这些条件。第 7 页 HLE 使用 2158 道纯文本题，禁止调用工具，取自 Artificial Analysis。与四月 Spark 报告对照时还需把数据子集写出来。本文未复跑这些基准，也未读取其测试样本。[原说明第 5–7 页](https://research.meta.ai/static/muse-glimmer-methodology#page=5) · [文件校验值](../manifests/meta-muse-glimmer-methodology-20261114.json)
