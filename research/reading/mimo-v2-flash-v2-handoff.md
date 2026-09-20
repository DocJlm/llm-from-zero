# MiMo-V2-Flash v2 交接

已完成固定PDF 31页全文、全部公式1—9、图1—8、表1—10、附录A—C和逐页视觉。SHA与manifest一致。状态记录在`mimo-v2-flash-v2-reading.jsonl`（10段），主笔记`mimo-v2-flash-v2-full-reading.md`，独立数学核对`mimo-v2-flash-v2-math-check.json`。没有改共享manifest、正文、配置或部署。没有运行上游代码/下载权重/测性能。

优先交正文的发现：

1. 39SWA+9GA，首层GA+dense是5:1模板的例外；256专家激活8，无共享。QK192/V128，partial RoPE64，SWA8KV/GA4KV。按实际头数核KV，不能无条件抄“6倍”。
2. sink是分母额外exp(sink)，等效零value虚拟槽；不是首token保留。32B dense的窗口/sink消融不能冒充309B MoE完整受控证明。
3. MOPD=student自行采样+按领域teacher逐token log概率信号+ORM优势；reverse KL方向是student||teacher。p/μ超阈值置零，不是PPO截断。固定前缀梯度已用3token中心差分核到1.45e-10误差。
4. 表7有BrowseComp低于最佳teacher6.3、创作低3.9等，不能写所有域无损合并。图6的AIME加ORM也不是每步更好。Self teacher需要checkpoint说明。
5. 3层MTP接受长约2.95—3.6；16K输入/1K输出表的3.6列约2.33—2.56倍。硬件/原始吞吐/采样方法缺失，不给任意设备速度承诺。
6. 附录reward hacking图用Qwen3-32B，环境残留future commits；关键词计数是代理指标。BrowseComp45.4→58.3是context management系统变化，不是模型参数训练增益。

下一步如用于lab：优先零value sink数值例子、精确KV计算、固定词表reverse-KL与采样/训练策略差异；V2模型源码与部署验证仍未读/未做，报告没有完整teacher/data/RL超参可供重训复现。

此前base固定PDF已完成600页文字与逐页视觉检查，原文件视觉缺口仍用partial记录，见`language-base-pdf-final-scope.md`。原Datawhale图/外链余项保留；此有界原报告任务完成后交回根代理安排，不另开上游大本。
