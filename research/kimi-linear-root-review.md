# Kimi Linear 研究交接复核

2026-09-20，root。全文审读协作者kimi-linear-primary.md、handoff、evidence.py和freeze.py；未因此宣称root本人通读28页原报告或4份FLA源码。协作阅读记录保持原作者归属。

冻结10文件SHA全部吻合。以runpy加载原创evidence.py的run函数，仅在内存重新执行32项CPU检查；结果对象与已保存JSON完全相等，未重写冻结文件。递推、显式转移与UT三角求解相互印证，端点/非交换反例与resource公式正确。

报告公式、教学修正与生产实现三层分开：非标量衰减次序不能互换；Gamma比值适合温和小例子，不能作为长上下文kernel；128×128状态与128维向量不同；3:1混合仍保留随长度增长的MLA缓存和二次prefill项。

可进入论文带读/实验制作，但家族历史、发布权重具体config、完整生产kernel和训练评测仍不属于此包的完成范围。
