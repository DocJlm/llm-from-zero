# 605/606 + Lab28 冻结交接

日期：2026-09-20。分工范围全部完成，文件保持冻结，交root全文审校、集成与浏览器验收。本代理未改docs、共享构建、依赖环境或既有603/604冻结文件，未发布。

## 正文及目标位置

| 草稿 | ID/order | 建议集成目标 | 正文字符/公式 |
|---|---|---|---:|
| `research/reading/transformer-block-drafts/residual-normalization-ffn.md` | `course-residual-normalization-ffn` / 605 | `docs/zh-cn/course/06-transformer/residual-normalization-ffn.md` | 9210 / 116 |
| `research/reading/transformer-block-drafts/decoder-block.md` | `course-decoder-block` / 606 | `docs/zh-cn/course/06-transformer/decoder-block.md` | 9928 / 37 |

每章6题，全部用`<details><summary>展开解答</summary>`。第一章手算LN/RMS及eps、错误时间轴泄漏、残差梯度与抵消、Pre/Post顺序、FFN逐位置/GELU/SwiGLU预算入口。第二章完整decoder-only数据流、标签只shift一次、头维/位置维区分、最终LN/词表CE、参数与共享、前向及梯度因果性、固定nanoGPT源码对应。训练循环留第七编。

## 交付代码及真实检查

目录：`labs/28-transformer-block/`，主程序`decoder.py`、`check_examples.py`、`README.md`、CPU版本`requirements.txt`、`validation/default/report.json`。

- Python3.12.10、torch2.8.0+cpu，CPU/float64、单线程、seed20260920、确定性算法。只使用已有`.venv`，未更换环境。
- 24项测试全部通过。包括归一化独立手算、较大eps、常数输入、偏移参数、PyTorchAPI对照、平移与负缩放边界、错误轴泄漏、F=-x抵消、Pre/Post零分支、FFN标量erf复算、参数逐项清单、权重对象身份、前缀干预、未来/跨样本隐藏梯度、一个权重有限差分、已知概率CE/忽略分母、backward不更新权重。
- 默认参数1936，共享后1880。8个token的随机未训练NLL=2.1902775297375063，均匀基线ln7=1.9459101490553132。
- 修改未来位置3，此前logits差异0；自身差异0.4200333758828423；缩短前缀误差1.1102230246251565e-16。位置1单logit对未来/另一条样本隐藏梯度均0，允许位置梯度范数1.0914962603469185。
- 错误LN时间轴使过去变化0.9234807674403785；零子分支Pre残差误差0，Post误差2.5275175931520213。
- 主程序只前向/反向，没有optimizer更新、无模型训练成果/吞吐/显存声明。

复验命令（仓库根目录）：

```powershell
.venv/Scripts/python.exe -X utf8 labs/28-transformer-block/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/28-transformer-block/decoder.py --out labs/28-transformer-block/runs/recheck
.venv/Scripts/python.exe -X utf8 research/reading/transformer-block-check-snippets.py
node research/reading/transformer-block-validate.mjs
```

验证器仅只读收集已有页面，不写共享catalog/build。它核对frontmatter、先修ID/路径/无环、关联ID、正文站内链接、12解答、153数学表达式的KaTeX/Vue编译、9份来源SHA（8本批+1既有Attention）、报告代码SHA、1个独立Python代码块。606的Python片段明确标注是已交付完整源码中的摘段，未冒记为独立脚本。

## 研究范围与待续部分

`research/reading/transformer-block-primary.md`有逐源具体笔记，`transformer-block-source-records.jsonl`9条范围。缓存全部位于获准的`.references/transformer-block-primary/`，manifest固定URL/版本/SHA，获取状态保持`acquired_not_read`，真实阅读以reading为准。

- GLU v1全部5页文字+图像完成，含4张表、脚注及参考文献；没有全文阅读其外链。
- LN v1文字1–4，图像2；RMS v1文字1–4，图像3/4；残差v3文字1–4，图像2/3；PreLN v1文字1–5，图像2/4/5。四份完整PDF仍为partial，其余页未读。
- nanoGPT固定`3adf61e154c3fe3fca428ad6bc3818b27a3b8291`源码1–204行实际复核，205以后本批未读、未执行上游；与之前范围重合不计新独立正文。
- PyTorch2.8 LN/RMS两篇API主文章完整读取；不含底层C++/整站。Attention v7复用原有明确局部记录，不新增全文声明。
- 技术边界：RMS式6需正缩放、eps导致近似；PreLN理论有单头/QK零初始化条件；GLU证据为T5去噪而非本实验；旧nanoGPT“LN不支持bias=False”注释不适用于torch2.8。

原Datawhale余项保留此前队列，此批未改动、未取消。当前内容没有未写占位，但论文剩余范围不计通读。网站构建、搜索、移动端与浏览器验收由root继续。

## 冻结SHA256

完整清单：`research/reading/transformer-block-freeze.json`。

- 605：`fe9bfffffbcb0972571ecfbfb674b7436ce11461f720be906adcb461b01fb382`
- 606：`84ec4ee2b3c3f8b858cb3ea4619b9c3679da9563c018e8c241029e393bf30760`
- decoder.py：`446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`
- checks：`c0e1a8b6ef291eb9f6054e346b4ca24e55b8caed242b30828a4c5c95c9d5a5c6`
- 真实报告：`5d9bb0c80808a6cb051ca1f3b434a1ee8c18b30871c29b8e1379896f38ddba58`
