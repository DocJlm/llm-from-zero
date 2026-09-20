# DPO 原始资料全文研究交接

2026-09-20，`/root/read_foundations` → `/root`。本批已完成作者阅读、原文/源码交叉检查与标准库算术核查；等待根代理独立审阅，不是已经发布的课程。冻结后不修改本批文件。

## 交付与来源身份

- 全文笔记：`research/reading/preference-primary-paper.md`。
- 实现笔记：`research/reading/preference-primary-code.md`。
- 真实逐页/逐文件阅读：`research/reading/preference-primary-reading.jsonl`，40条；27 PDF文字页、13选定文件（LICENSE标non_tutorial）。其中22页原图实际查看，全部图1–5/表1–10覆盖；书目阅读不计被引论文。
- 核查解释：`research/reading/preference-primary-checks.md`。
- 原创标准库核查/独立验证器：`research/preference-primary-arithmetic.py`、`research/preference-primary-verify.py`；正式JSON分别为 `research/preference-primary-arithmetic.json`、`research/preference-primary-validation.json`。
- 获取脚本与三个获取manifest仍保留原“获取”状态，完整文件及SHA列表由 `research/reading/preference-primary-freeze.json` 给出；freeze自身不进入自身列表。

原文 `2305.18290v3`，版本日期2024-07-29，核查日最新可验证仍v3；PDF27页 SHA256 `92cb3a2b71362acda98a789b03d88688fd33cf5fcf13f81d2b1de30ee7d3b67a`。缓存 `.references/preference-primary/dpo-v3/`。

官方源码 commit `f8b8c0f49dc92a430bae41585f9d467d3618fe2f`，由git ls-remote固定；13文件全文已读，包括loss/trainer/data/config和LICENSE。缓存 `.references/preference-primary/direct-preference-optimization/`。未获取权重/数据集，不安装原依赖。

## 需要后续写作者知道的结论

1. BT/KL重参数化需同提示、β>0、reference支持及有限可归一化Z。规范化reward等价类不是唯一真实偏好，也不是对任意参数模型训练最优性的保证。
2. p17 A.4逆序margin及末行权重与p4 Eq7/p5/p20不一致，实际图像确认并用非零margin差分定位。正确表达式以loss定义推导，源PDF不改。
3. 官方实算是回答内token logps求和、外层pair mean，labelshift和-100排除prompt/PAD；EOS先追加后可能被截掉。对不同长度回答改mean会改变目标。本批完整80个构造logit差分验证这一输入/梯度口径。
4. 给出真实标量梯度一步：chosen绝对概率与pair loss同时下降，作为“相对概率比”教学反例。不是语言模型成绩。
5. 官方注释beta→0不能理解为reference-free；固定scores下loss趋log2、梯度趋0。reference-free模式的loss与日志reward定义也要分开。
6. HH里的Best128是作者因第三方PPO不佳采用的代理，不是同模型同预算新PPO实验；GPT4提示改变胜率和agreement；表10存在已承认的算术错判；这些限制要连到报告具体证据。
7. 固定仓库README命令/默认中 `ipo.yaml` 与 `blank_model_fp32.yaml` 都HTTP404，代码分支存在不代表默认命令已可复现。源码保存不足以精确断点续训，微批整除条件等见实现笔记。后续原创实验自行制定清楚输入条件。

## 实际验证

标准库核查17类断言；完整80logit坐标差分作者误差6.40e−12，独立算法/h复算5.57e−12。来源69文件SHA、异cwd全报告相同、拒绝覆盖与原SHA不变通过。第一次报告仅描述性检查名写100而实际80；旧JSON保留，数值未改，正式已更正。

```powershell
.venv/Scripts/python.exe -X utf8 research/preference-primary-verify.py
```

正式算术报告SHA：`6fe70867e68cad03f17ee13398ebac9867b9ed9ba5484fc4e346b25439274ac9`。

未完成：本任务没有课程草稿、Lab、模型训练、API复测或全仓通读；没有把后续IPO/CDPO参考入口计全文。已获下一步授权只做1007与Lab55具体教学/实验设计，另用 `research/dpo-design-*` / `research/reading/dpo-design-*` 新路径，不修改此包，不提前新增Lab实现。
