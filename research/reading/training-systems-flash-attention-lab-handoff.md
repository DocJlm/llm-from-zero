# Lab70 静态实施交接

2026-09-20。四个实施文件和作者静态记录已完成，**尚未执行数值或 CLI**。保持当前源码供独立审查及首次固定运行。

入口：`labs/70-attention-tiles/run_lab.py`。输入：`labs/70-attention-tiles/config.json`。算法：`labs/70-attention-tiles/mechanisms.py`。读者说明：同目录 `README.md`。

完整静态范围、逐文件 SHA、合同和未验项见 `research/reading/training-systems-flash-attention-lab-author-check.md`。核心身份：

| 文件 | SHA256 |
|---|---|
| mechanisms.py | `5b2e12ed68945660f36092987e32311a2d8031fd391c45ebbc1c17f46f2952b5` |
| run_lab.py | `689be0b1230eda7f60903f963cbdac8136dd760599e62aabaa701c30f562083e` |
| config.json | `115f40d41ac4e6972663823939d4fc38c72e8a56a93748c2d8eecf4185d4c11b` |
| README.md | `95a08a4d43af4509ccc72551bbb3df1f5fe33ae732195bd3a022c6ca85562f06` |

实现采用固定 5×7 输入、Br=2、Bc=3/2、反向与正向扫描、两个独立扰动、合法分数加 1000、完整 38 梯度与三个中心差分。计划为 8 dense F + 6 tiled F + 1 标量 Jacobian B + 1 分块重建 B，即 14F/2B。没有自动求导、优化器、随机输入、计时或 GPU 路径。

已实际通过的仅是两个源码的 AST、config JSON、四份合同 SHA、固定调用表/梯度结构和禁止依赖的静态检查。还没有生成结果目录，没有任何已通过的数值检查可写入正文。

后续首次运行命令（尚未执行）：

```powershell
python labs/70-attention-tiles/run_lab.py --output labs/70-attention-tiles/results/reference-v1
```

输出目录必须不存在；已存在时不覆盖。正常或失败都会尽量保留阶段记录，磁盘故障与强杀除外。没有自动重试或追加预算。

保存核验命令（同样尚未执行）：

```powershell
python labs/70-attention-tiles/run_lab.py --verify labs/70-attention-tiles/results/reference-v1
```

该模式只读已保存 JSON/SHA、来源/配置和数组关系，不导入机制模块，不调用 exp 或 F/B。另一 cwd 核验应传脚本与结果包绝对路径，来源继续锚定仓库；没有另一次完整数学重跑的隐含成本。

来源清单在运行前绑定三个生成文件及四份固定设计。README 独立于生成源码身份，便于后续如实更新执行状态；不能因此更改已生成数值或来源。自带文件清单不是外部抗篡改信任锚，保存核验与独立数学参照承担不同工作。

待负责人完成：独立静态复核、唯一首次执行、实际误差/梯度/保存报告审查及所需窄 CLI 行为核验。未实测的 GPU 条件、性能、显存和训练效果仍为空；不要将 CPU 机制通过推广到这些方面。交接后停止写入，不修改共享正文、既有冻结或 Git。
