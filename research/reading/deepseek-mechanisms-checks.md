# Lab14：实际检查范围

日期2026-09-19。原创CPU实验，不是官方模型运行或训练复现。

已完成 `labs/14-deepseek-mechanisms/mechanisms.py`、`check_examples.py`、固定requirements及完整README。实现单层float64 MLA两种计算顺序、带绝对位置mask的分块缓存、MoE原始分数/修正偏置与分组路由、负载反馈示意、MTP位置对齐及条件缓存算术。没有权重下载、API或GPU调用。

实际环境Python3.12.10、NumPy2.5.3。18组检查全过，含独立普通Python标量Attention oracle、3组维度×5种种子、未来输入隔离、不同分块一致性、RoPE范数/相对点积、路由和MTP边界。`deepseek-mechanisms-validate.py`再次对保存的三种MLA输出使用标量oracle核对，并以Python排序/求和复算两条路由系数；MTP索引和缓存字节单独核算。

正式结果 `deepseek-mechanisms-run-20260919/report.json` 未覆盖。最大展开/吸收输出差 `5.551115123125783e-17`，完整/分块输出差 `6.245004513516506e-17`；这只是小矩阵float64舍入误差。第一个路由示例选择专家2和1，输出门权约1.145833/1.354167，和为2.5，原始分数而不是bias修正分数决定比例。

参考V3配置在B1/L61/T131072/潜512+位置64/2字节条件下，KV部分算得9,210,691,584字节=8.578125GiB。这个估算不含权重/工作区/并行复制，更不是设备峰值实测或总内存。

验证器实际启动默认CLI，确认临时cwd无输出文件；保存到新目录后再使用同目录，确认非零退出/FileExistsError且旧report逐字节未变。独立验证结果保存在 `deepseek-mechanisms-validation.json`。

README安装命令仅按既有Python/NumPy要求编写；没有重新安装环境，没有在macOS/Linux实际执行。正式实验不实现query压缩/YaRN/FP8/MTP网络/完整训练控制器，不支持任何训练收益或GPU吞吐结论。

后续进度：三篇网站页已完成内容审校、5个独立正文块与额外算术核查、两次生产构建和手机/桌面局部验收，详见`../deepseek-v3-browser-review.md`。这不表示DeepSeek整个家族或全书完成。
