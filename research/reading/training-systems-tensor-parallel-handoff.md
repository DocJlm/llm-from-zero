# 1212 TP/SP/CP 研究交接

2026-09-21。状态：本轮限定研究已完成，交接后停止修改；设计为待root接收的候选，尚未实现或执行。没有课程正文、Lab、实验结果或Git操作产物。

## 已完成与入口

- `training-systems-tensor-parallel-reading.md`：真实逐页/阶段台账。Megatron-LM 1909.08053v4（2020-03-13）15页，完整TXT+PNG阅读，全部正文、图表、附录A–E及生成样本均已读；未把引用文献算作已通读。
- `training-systems-tensor-parallel-notes.md`：15351字节中文技术笔记，TP前后向布局/逻辑损失，物理weight轴，复制与分片初始化，SP AG/RS/复制bias梯度，CP远端KV及dKV归属，TP2CP2DP2组表与资源/性能边界。
- `training-systems-tensor-parallel-acquisition.json`：原论文/摘要及30页文件身份，共32条。原acquired_not_read字段保存获取阶段事实；最终阅读状态以reading为准。
- `training-systems-tensor-parallel-code-acquisition.json`：8源码、2版本化HTML、2正文提取TXT、2图，共14条。官方tag core_v0.15.0的解引用commit为 `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`。8源码仅读台账范围，不称整个文件/库通读；两官方文档article正文及CP两图完整读。
- `training-systems-tensor-parallel-design.md/json`：TS-F两份输入/合同，只有一个MLP fixture与一个短attention fixture。MLP同一数据比较完整/TP/TP+SP三路径，22参数+8输入导数；CP同一数据比较完整/逻辑跨owner KV两路径，24输入导数。计划总5F+5B（其中2次dense/autograd、3次标准库解析），0update/0随机/0FD/0通信。当前全部未执行，不能写通过误差/成绩。
- `training-systems-tensor-parallel-freeze.json`：本次产品与46个缓存文件的准确字节/SHA清单；不自哈希，不包含未来审校或任何别人的产物。

## 主要教学结论

1. 列并行先切中间特征、逐元素非线性可本地做；行并行产生同一输出坐标的部分和。bias只加一次；dX汇总各特征片贡献。f/g自定义反向必须附单个逻辑目标及复制语义。
2. SP沿现有TP组分序列激活，不额外乘设备数。输入AG/输出RS与反向配套，复制参数收到不同token贡献时要汇总；用同一MLP的输出bias显示这点即可，不扩LayerNorm/dropout实验。
3. CP的本地Q仍需要合法远端KV，dK/dV需累加不同query owner贡献。CP不直接切权重，其参数梯度同步通常合并进DP+CP组；全局token目标仍须明确。
4. CPU初始化的临时完整master与GPU局部分片RNG不同，不把同seed当跨TP度相同权重。教学fixture固定完整参数坐标，避免随机初始化混入布局对照。
5. 固定dense源码world-size采用TP×PP×CP×DP。guide笼统乘EP的说法不能直接用于dense/专家折叠模型；本章EP=1，细节留1214。
6. CP文档的OOM/重叠绝对措辞和缺少完整环境的加速比不作为保证。原论文弱扩展/强扩展、8.3B头配置与不同效率口径分开记录。

## 实际检查与未完成边界

最终对原论文清单32条与现代清单14条逐一用标准库重新读字节核SHA/长度，无不符；JSON均可解析。对设计只做文档/输入/形状/公式纸面核对，没有机制程序、Torch导入、autograd、exp/softmax计算、模型、GPU、训练、worker或通信。没有运行上游命令/安装依赖/付费。

官方仓库身份通过只读 `git ls-remote --tags` 获取，未修改本项目Git。GitHub tags API曾403，文档旧入口曾失效，已记获取范围；改用官方tag只读查询，不把失败当不存在或阅读完成。pypdf提取提示旋转文字不足，15页均补看PNG。

外部Transformer Engine的ring/CUDA后端没有固定/读取；本次到Megatron wrapper的CP参数传递为止。不声称已经验证版本组合/消息次数/负载均衡/硬件速度。原论文以外的SP论文2205.05198、2104.04473、GPipe本轮未全文阅读；后两项由root另研究，不重复。设计不占新的Lab编号，等待root审阅后单独授权实现。

可备份本前缀的8个研究文件（含freeze）；`.references/`共46文件仅缓存，不提交。此研究包不包括先前独立交接的Lab72只读review，它已有独立身份。
