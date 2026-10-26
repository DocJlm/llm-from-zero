# 来源与修改说明

本包是《零基础入门大模型》的原创教学程序，不是下列团队的官方实现或模型复现。

- [Seed1.5-VL v1](https://arxiv.org/abs/2505.07062v1)：视觉2×2池化、单视频81920预算与六档帧表示。原报告77页已读；完整私有预处理/预算分配器未公开，包内相位、截取、4-token开销与80毫秒事件均为原创假设。
- [BAGEL v3](https://arxiv.org/abs/2505.14683v3)：图15两种可见关系与图像Rectified Flow。37页全文已读。14槽示意矩阵只表达结构，省略实际special tokens/patch长度。
- [BAGEL固定源码](https://github.com/ByteDance-Seed/Bagel/tree/a2fa77dd8caeefc41e6607ae0ec17408d3f4ee9f)：commit日期2026-05-04，晚于报告。采用的13文件已读；18个原定义在受控CPU替身/张量上核过，未运行神经模型、GPU内核、完整Notebook或FSDP。
- 核读路径包括data/data_utils.py、data/dataset_base.py、data/transforms.py、modeling/bagel/bagel.py、qwen2_navit.py、inferencer.py、inference.ipynb以及训练/检查点辅助。来源清单与实际行范围见仓库research/reading/seed-vision-code-v1.*。
- 50个时间点对应49更新、shift1/3在(.4,1]中分别30/41次CFG，是选定代码有限核查例；本包改为原创有理数数学实现。临界浮点行为、真实生成质量、加速路径未因此复现。

主程序与独立复核器均为原创，未捆绑上游源码、PDF、权重、图片或数据集。根仓库Apache声明与modeling/bagel/modeling_utils.py中的CC BY-NC4.0文件头分别记录；不能宣称上游全部资产统一许可，该辅助文件没有复制到本包。上游材料仍由原作者持有并按各自许可使用。
