# Lab 42 修复后独立复核

2026-09-20。此记录补充 `gemini-lab-peer-review.md`，保留初审问题与全部旧证据。审查者只写同前缀复核文件，没有修改 Lab。

## 当前结论

当前 `reference-v3.json` 对应的 Lab 42 通过复核。F1 固定分母、F2 协议预算别名均已修复；平面标量类型合同、实际数据/提示哈希及极小概率处理也已验证。修复期间另外发现的极端高成功概率舍入错误已在 v3 修复。本次未发现仍需阻断交付的问题。

原 22 项检查全部通过。独立复核包括：

- 六组任务配置：单题稀疏成功、单题全成功、单题全失败、原任务集复制两遍和三遍、五道不同成功分布的任务。报告中的平均 pass@2 与精确分数 oracle 一致，复制任务不再改变均值，也不再产生大于 1 的概率。
- 修改右侧嵌套预算到 1000 步，左侧保持 500 步；差异结果包含 `budget`。右侧工具列表追加条目也不影响左侧。
- 从新输出保存的实际学习记录重新生成按键排序、紧凑分隔、UTF-8 的 JSON 字节串，重算数据哈希；从保存的提示原文重算提示哈希。两侧协议均吻合。`inputs` 中的 `run_lab.py` SHA 与当前装配代码一致。
- 对 `True、1、1.0、'1'` 的 16 种 gold/prediction 配对，只有同类型同值被接受。嵌套字典、列表、None、NaN、无穷值按声明拒绝。README 明确是平面有限标量合同，不承诺完整 JSON Schema。
- `1≤n≤16` 的全部有效 `c、k` 共 1,632 组，使用精确 `Fraction` 不放回概率 oracle 核对，绝对误差不超过 `1e-15`。
- `n=10^17、10^20、10^100，c=k=1` 的极小非零概率保持正确。`n=10^17，c=n-1，k=1` 现在返回 float 可表达的 1.0，不再因 `c/n` 舍入成 1 而使 `log1p(-1)` 报错。实现分别选择 `log1p` 与失败概率的 `log`，没有改变组合定义。
- 扰动实际 `build_report()` 读取的全局测试集标签、候选与贪心答案，验证集和阈值选择保持不变，测试准确率按新标签改变。没有发现测试标签进入阈值选择。
- 当前完整报告逐字段复现 `reference-v3.json`；原 `reference.json` 和 `reference-v2.json` 均保持原 SHA。运行前后所有 Lab 文件 SHA 一致。原检查中的异目录运行、拒绝覆盖也通过。

## 分阶段证据

| 证据 | 对应状态 | SHA256 |
|---|---|---|
| `gemini-lab-peer-review-evidence.json` | 初审，18 checks，F1/F2 可复现 | `76af12ce9e35753999ce1ddd1a607fe278a70462fc77be889a0b3fe97913495e` |
| `gemini-lab-peer-review-recheck-evidence.json` | v2，22 checks，F1/F2 已修复；保存极端高概率异常 | `43bb2dbd162d30cab6d0409d5baa19a5aa3f4257474ccf71535957f36c2ba4d4` |
| `gemini-lab-peer-review-recheck-v3-evidence.json` | v3，全部针对性复核通过 | `198859d473c4723603bc8c11a1cbdfc6f7f7d1de3d1cf28c932d179dfad683e1` |

```powershell
.venv/Scripts/python.exe -B -X utf8 research/reading/gemini-lab-peer-review-recheck-v3.py --output research/reading/gemini-lab-peer-review-recheck-v3-new-run.json
```

脚本输出限定同前缀，默认拒绝覆盖。旧复核脚本是对应旧快照的历史证据，不用于检验后来的代码。

## v3 固定快照

| 文件 | SHA256 |
|---|---|
| `checks.py` | `dba8432d7489ba18e7e49b9ce5959396de6d7023f92ca51153be61e69ec9addc` |
| `fixtures.py` | `74342631e60a39f40b8c2ebc53dbc3b747bb49a56e67ef249d1323ae16addb11` |
| `mechanisms.py` | `ef158570f5602017a6786503653ff418245eb6bd2d3e911176115e7163dd451a` |
| `run_lab.py` | `8ea1db7d9640b6fe933104b0eb58219620d2198b271d7caec555385e7220793a` |
| `README.md` | `755316ca88466b2bc6788a4df3b7f8333bbb541e64b406ff9590218bd0a91307` |
| `results/reference.json` | `6dc764112a806d5f4447e1c08d84959791141edf3c64c315cd3ed154183690df` |
| `results/reference-v2.json` | `6b63d66d9f6596cf043ee284247e23fad6c6460fee315497507b9b7eeb0e5f28` |
| `results/reference-v3.json` | `e6e63916cb3848d8804ea413f73126fb264ed08bb2d21a751ba875a24d8a7a4b` |

范围仍为构造数据与 CPU 标准库程序。没有 Gemini 能力测量、付费 API 调用、真实模型采样或全量训练。六份读者草稿的审查另见 `gemini-topic-peer-review.md`。
