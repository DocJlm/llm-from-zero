# 第19批交接：kernel正确性与对照条件

2026-09-19，hello-gpu固定提交`9abf09618682c9c65ad5dfe288ceb9fa06a8e315`。20份完整源码/报告在`systems-batch19-gpu01–07.jsonl`：10份kernel源码、8份运行/profile脚本、2份同步修复报告。累计750条阅读记录、251篇独立正文；2734个已下载文件SHA256均通过。无编译、上游脚本或GPU执行。

- Reduction使用±1交替输入，偶数主尺寸真值为0，遗漏抵消可逃过检查。HIP逐次包含输出memset，Triton不含；logical bytes未含reset/partial/atomic，不能当物理带宽。
- Softmax同步修复在LDS重用前增加barrier。baseline线程串行行与fused块内并行同时改变并行方式和kernel数，不能将全部收益归因fusion。输出复用没有每版poison。
- Attention online kernel不物化N²，但host即使只选online仍分配scores/probabilities两N²数组；Triton先构造N² GPU参考，程序峰值不能代表算法最低显存。教学逐key同步实现也非FlashAttention效率结论。
- HIP Attention/RMSNorm使用std::max归约abs误差而无finite检查，NaN可能被忽略；Triton max传播NaN导致比较失败，应逐实现区分。RMSNorm允许NaN epsilon穿过`<=0`校验是静态反例。
- Matmul HIP/Triton输入、容差、reference不同；tl.dot和torch矩阵精度策略未显式固定，FP32 dtype不保证计算路径一致。HIP显式poison+finite较完整，不能泛指全项目都漏NaN。
- 同步回归两JSON全部字段已读，SHA与当前Softmax/Attention源码匹配，但原始日志/运行未核验，报告数据仍是上游证据。报告主要证明特定边界正确性，非独占硬件性能结论。
- 八份run/profile脚本使用staging与回滚，但仅凭命令退出成功，不检查CSV目标kernel、源码/环境指纹；失败后的旧目录不能当本次成功结果。标准edge集合小于回归报告集合。

继续第20批：剩余GPU教学支持源码与实验记录，再转应用系统正文。公式/硬件语义待原始资料核查；以上未伪称动态复现。
