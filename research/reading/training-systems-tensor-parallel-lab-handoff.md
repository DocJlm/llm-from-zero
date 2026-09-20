# Lab74 静态实现交接

2026-09-21。两fixture的静态实现、README、作者检查完成，交接后停写。此为实现作者自查；根任务另行独立代码复核、私有备份及首次执行。当前没有数值结果或完整运行通过声明。

## 路径与状态

目录 `labs/74-tensor-context-parallel/` 有7Python源码、完整config.json与README，共9文件。七源码为scalar_ops、mlp、context_attention、references、checks、protocol、run_lab；职责与逐文件SHA在 `training-systems-tensor-parallel-lab-author-check.md`。

入口run_lab SHA256 `110e5a58652c96d900c1ed8ee0f12e16c59d187dc527b5442de161e003a8f956`；config `7e58d610984856941d6764ff03a6ac9b101ee5bbe8a8b6e22960035598664847`。严格生成身份绑定7Python+config与冻结design.md/json/notes三合同，共11条；README记录交接身份但不强制纳入结果生成绑定，允许后续如实补读者说明。

本轮完整读冻结notes/design.md/json/handoff/root-intake；没有新阅读全文或上游源码。实际只做文件写作、AST/静态节点、JSON相等性、SHA；**0Torch/Lab import、0CLI、0F/B、0autograd、0erf/exp/sqrt或候选数值、0update/随机/FD/通信/worker/benchmark**。没有results或`__pycache__`。未改Lab73、冻结研究、docs或Git。

## 固定实施范围

MLP一份输入三路径：dense Torch/autograd、TP解析、TP+SP解析；22逻辑参数及8输入导数。TP的c物理复制但目标只一份，SP的c按不同token贡献SUM。CP另一份输入两路径：dense Torch/autograd、完整逻辑KV拼接/本地Q解析；全局因果10合法位置，24输入导数，0投影参数。候选和参照没有共用数学/导数helper。

计划5F5B、2autograd、3解析B，0update/随机/FD/真实通信。MLP两owner局部块、SP输入/上游AG、输出/dX分片、CP KV来源/partial dKV/归还等数组完整保存。七检查组含207个全坐标值比较，原容差`1e-12 + 1e-10*abs(ref)`不改。候选显式special预计sqrt5/erf32/exp42，由实际计数核；不是对Torch内部算术计数。当前没有误差结果。

## 首次执行入口（作者未运行）

用项目已有PyTorch2.8.x+cpu解释器，根任务完成独立复核/备份后，可唯一执行：

```bash
python labs/74-tensor-context-parallel/run_lab.py run --output labs/74-tensor-context-parallel/results/reference-v1
```

新目录排他创建；已有目录会拒绝，不覆盖旧包、不自动重试。guard在其余import/目录前，Torch直到run内部加载参照运行时才导入。源/合同按脚本根定位，输入原字节复制入包，保存实际Python/Torch版本与device/dtype。

后续只读验证命令可为：

```bash
python labs/74-tensor-context-parallel/run_lab.py verify --result labs/74-tensor-context-parallel/results/reference-v1
```

它仅标准库读源/输入/结果SHA、保存结构和计数，0F/B/0Torch，不从结果目录动态加载代码。异地cwd可使用绝对脚本/结果路径，不需要再跑数值路径证明定位正确。manifest最后写，完整包须其与report/progress一致；failure存在即拒绝。JSON只存有限raw score和独立mask，不把内部负无穷写成非法常量。

## 建议独立静态复核重点

1. 所有目标只除全局4一次；TP复制不增目标，SP c汇总不平均；A/a/B片坐标与实际复制c分账。
2. exact GELU对应approximate=none，解析反向读取保存CDF；全30个MLP导数与24个QKV导数都对齐参照。
3. CP mask用全局query/key位置，dQ独有、dK/dV按相同全局坐标SUM并归还；未另跑错误attention或ring算法。
4. 五条路径F/B attempt/completed、两次autograd及解析special预算；失败当前共享sink保留已完成数组/部分累计值，不把pending路径的0调用当0数值。
5. verify无Torch/候选import与动态代码加载；README维护不影响代码绑定；最终写入失败标第7组/完整包边界。

无需扩成额外fixture、随机/FD扫描、GPU/通信试验或通用故障矩阵。真实多GPU、TE/Megatron兼容、性能/峰值、混合精度、LayerNorm/dropout/RNG、任意形状mask均未验证，继续保留研究已列的条件边界。
