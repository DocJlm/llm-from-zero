# 910 / Lab51：root 独立审校与修补

2026-09-20。全文读章稿、README、作者交接和六份 Python：mechanisms、state_io、oracle、verify_saved、run、check_examples。原20项冻结身份核对通过。Mamba两篇原报告的协作全文和root局部复核沿用此前记录，本轮不冒记再次通读88页。

主推导与六道题逐项核算，没有发现算术错误；章稿11处 quad/qquad 漏反斜线，KaTeX把它们当普通变量仍能渲染。仅正式页面修正，原稿和作者freeze不改。真实运算的边界保留：不含Conv、门和完整Mamba；精确ZOH与源码ΔBx分开；有限状态字节不代表训练内存。

## 新的独立输入

`selective-state-independent-checks.py` 使用预定seed5109，B3/T8/H2/P2/N4，文档在不同时刻切换、首中尾padding、第三批全padding、非零初态。用新的标准库逐坐标循环核递推/展开/分块三路，每路三种计划；最大输出/末态差4.1633e-17。padding第三批保留初态，新文档首位置只含当前写入。

新损失同时含输出和最终状态的不同随机线性泛函，补作者仅输出目标以外的反传路径。六组变量分别做方向导数，三方法18次，固定h=1e-6，最大误差4.0784e-11。另在padding后的cursor4用chunked接dense，输出/末态差2.7756e-17。保存实际数组及源SHA，未据此推语言质量、吞吐或硬件结论。

## 保存验证器遗漏及修补

原独立验证器核数值前缀，却没有逐项核schema、core_version和完整核心源码清单。只改这些字段并重新计算公开摘要的三个副本，都曾通过。该操作隔离的是语义检查遗漏，不是将哈希当认证的安全测试。

修补只改verify_saved.py与README。先原样归档六Python、fixture、README共8文件；旧cpu-fixed-v1及作者20项freeze保持原字节。当前验证器对完整identity做规范化比较，包含精确字段集合、版本和源码清单；顶层、graph声明、前缀元数据也验证。新的13个配置变体全部拒绝。

运行当前入口生成cpu-fixed-v2，154项通过。v1/v2报告除了verifier源码SHA以外完全相等，数值误差、输入、参数、检查点都不变。原v1用归档验证器仍通过；当前v2验证结果与该旧结果逐字段相同。此轮没有增加或改变模型算法，没有将相同的252差分计成另一套独立算法检查。

代码检查详见 `selective-state-repair-checks.py` 与 `selective-state-repair-results.json`。新的方向导数与三路检查在 `selective-state-independent-results.json`。网站验收另见 `research/state-models-site-review.md`。
