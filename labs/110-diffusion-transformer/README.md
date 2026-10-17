# Lab110：用Transformer预测扩散噪声

本实验配套1614。当前为起步阶段：已有原创有限算术与作者扩散辅助函数的有限CPU核查；B/C/D完整设计、训练执行器、正式章节与网站交互尚未完成。没有模型训练、权重/数据下载或图像质量成绩。

## 已保存的A证据

`a_foundations.py`只用Python标准库，真实首轮结果在`results/a-foundations-v1.json`，8组通过：

1. 两通道4×4数组的切块、块内顺序和原始数组逆重排。
2. 两个不同patch被指定线性映射映成同一向量的反例。
3. 32/64潜空间与2/4/8三种patch的六组形状。
4. 主体矩阵乘法MACs与注意力矩阵元素数的不同增长率。
5. 标量链式法则：零输出头先有梯度，再到零门，最后分支权重；不是DiT训练。
6. 三通道/四通道CFG结果及保留方差输出。
7. 零方差参数对应几何平均方差、无clamp时可外推。
8. 固定更新数与固定计算预算的区别。

运行命令为`python -X utf8 labs/110-diffusion-transformer/a_foundations.py`。脚本拒绝覆盖已有结果；阅读本项目附带证据无需重跑。需要重做时，在自己的副本中明确换一个输出版本，保留原记录。

作者扩散代码有限核查使用`research/check-dit-execution-v1.py`和`research/dit-execution-check-v1.json`。它依赖本地未提交的固定源码缓存；仓库读者可查看保存报告和来源SHA，不能误以为只克隆本仓库即可运行该研究脚本。该检查不实例化DiT、timm或VAE；当前Python/Torch结果不等于作者历史环境复现。其实际通过与失败以报告为准。

## 后续实验设计

B将固定原创任务、输入划分、U-Net/DiT公平对照、patch/深宽/条件/初始化及两类预算；C固定作者提交、依赖、权重、采样器、解码器与评测；D补齐CPU到多GPU、累积/EMA/随机恢复/尾批与资源合同。当前这些路线尚未冻结，结果均未产生。不要使用Lab109的未运行权重作为已存在输入。

制作合同与来源见`research/reading/multimodal-dit-intake-v1.md`和`research/reading/multimodal-dit-primary-v1.md`。原创教学脚本不复制上游实现；固定作者代码在`.references/`只作核查，原作者仓库声明CC BY-NC4.0，后续复用须保留原许可、来源与修改说明。
