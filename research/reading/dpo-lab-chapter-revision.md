# 1007 DPO：独立编辑意见后的章节修订

2026-09-20，作者 `/root/read_foundations`。依据已经全文读完的 `dpo-chapter-review-editor.md` 六项意见修订候选正文。根代理接管正式页面、全站构建和浏览器验收；本记录不替代这些检查。

## 原稿与新稿

原作者候选已逐字节归档到 `research/reading/dpo-lab-chapter-author-v1.md`，SHA256 为 `28bd14857c6360a610ac346965c5e0c0a6abd276233ab296c7aa37b3cf1f5082`，与独立编辑实际审读身份相同。

修订后的候选仍在 `research/reading/dpo-drafts/direct-preference-optimization.md`，SHA256 为 `4dbed198102149593c94c252d725ad8255b02cf3c72f53a87b471d8ac3e6fc30`。正式目标和 id/order 不变。

原 `dpo-lab-freeze.json` 保留不变。其正文路径在修订后应通过本归档映射核验，不能再把旧稿 SHA 套到当前候选上。新 `dpo-lab-chapter-revision-freeze.json` 单独记录本轮产物与当前正文身份。

## 六项意见的落实

| 意见 | 修订及核对 |
|---|---|
| 首次策略符号 | 补为 `\pi`，与后续推导一致。原拼写能通过语法检查，说明公式检查仍需读含义。 |
| 开场候选重名 | 开场改“回答一/回答二”，后面三个候选继续 A/B/C；原语料和 fixture 未变。 |
| 净转移量 | 明写 A 从 1/2 降到 1/4，C 从 1/4 升到 1/2，B 不变，净转移 1/4。 |
| 回答前缀来源 | 改为偏好数据中给定的前缀，避免误解为必须另有教师模型。 |
| batch 与时间轴 | 第二代码块和对应输出说明均改成“所有样本位置 0”，实际索引仍为 `[:, 0]`。 |
| softplus 首次出现 | 补出 `softplus(z)=log(1+exp(z))` 及其与 `−log sigmoid(2θ)` 的关系；据定义代入负参数，符号一致。 |

精确的九处字符串替换及前后文本保存在 `dpo-lab-chapter-revision-changes.json`。九处替换对应六项编辑意见，其中开场指代和时间轴说明分别需要改多处。作者复读了这些段落的上下文；没有增加新的实验结论。

## 本轮实际检查

运行现有的两个只读验证脚本，并使用新的输出路径：

```powershell
.venv/Scripts/python.exe -X utf8 research/dpo-lab-validate-content.py --output research/reading/dpo-lab-chapter-revision-content.json
node research/dpo-lab-validate-math.mjs research/reading/dpo-lab-chapter-revision-math.json
```

三段独立 Python 代码重新执行通过，四条内部链接仍指向已有正文。第二段打印目标数 `[6,3]`、损失 `0.69314718`、所有样本位置 0 的梯度总量 `0.0`；这里只改了输出标签。KaTeX 严格语法检查通过：20 处显示数学、93 处行内数学，共 113 处。新增两处行内数学来自 softplus 解释。

六题及答案没有改动；独立编辑此前逐题核算通过，本轮没有将容器数量检查称作重新证明全部答案。修改仅涉及正文说明和代码打印文字，不重新运行 840 参数差分或训练。

`dpo-lab-chapter-revision-freeze.json` 生成前逐项核验原冻结的 33 个文件和 5 个只读依赖：仅旧正文通过归档位置读取，其余原路径必须字节完全相同。正式实验报告仍为 `labs/55-dpo/outputs/cpu-formal-identity-v2/report.json`，SHA256 `cc5281bda7c31f56a4987cad1214ac1fded0c7dce92a76c2f880433d1af83b3c`。这一步是文件身份核查，不冒称再次训练或再次执行根代理的独立梯度检查。

本轮未修改实验、原设计/研究、docs 或共享文件，未做 commit/push。章节修订完成后再次冻结，交给根代理集成与页面验收。
