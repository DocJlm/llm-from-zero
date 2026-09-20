# Llama 接续：Lab 修补与两篇论文稿交接

2026-09-20。范围仅为本轮获准路径；未并站、构建全站、提交、push或部署。旧freeze和所有旧results保留。

## 交付文件

- `labs/45-llama-supervision/README.md`、新增`sources.json`：补固定来源，纠正旧结果字段的精确状态，收窄JSON保存范围。Lab45算法、检查和所有结果不变。
- `labs/46-llama-routing/{mechanisms.py,checks.py,run_lab.py,README.md,sources.json}`：新增专家参数账、6项针对性测试及来源。新增`results/reference-v2.json`，不覆盖旧`reference.json`。
- 两篇已有实验稿：`research/reading/llama-drafts/llama-supervision.md`仅改来源/输出描述；`llama-routing.md`增加参数账、更新结果版本/检查数与第6题。
- 新论文稿：`research/reading/llama-drafts/papers/llama-2.md`（paper-llama-2 / order125）；`papers/code-llama.md`（paper-code-llama / order126）。各自有具体输入、方法/公式、原表条件、可运行算例和6道详解。

需要修改的7个原文件在任何修改之前已逐字节复制到`research/reading/llama-resume-before/`，相对路径、bytes、SHA记于该目录`manifest.json`。归档完整性本轮实核通过。新文件无旧版归档；开发中产生的审计/静态检查旧记录也原样保留。

## Lab46 新账实际数了什么

`parameter_ledger(router,a,b,c,selected_indices,bytes_per_parameter=2)`读取真实张量shape和numel，按每token实际路由索引汇总选中专家。router的全部参数也计入使用集合。合同限定独立命名矩阵，共享分支为固定`.25*x`，无可学习参数；它不是weight tying/底层storage别名去重器。

| 条件 | router | 全部专家 | 驻留总量 | 每token参数集合 | 假定2字节/权重 | 实际float64权重元素字节 |
|---|---:|---:|---:|---:|---:|---:|
| d2/E3/h2/k1 | 6 | 36 | 42 | 18 | 84 | 336 |
| d2/E6/h1/k1 | 12 | 36 | 48 | 18 | 96 | 384 |

总驻留和每token使用不是同一个数。两种结构的能力、FLOPs、速度没有由此证明相等。参数字节仅是指定权重元素量，不含优化器、梯度、激活、KV、工作区或分配器峰值。条件2-byte存储与真实float64算术并列写清，不伪造硬件测量。

新增检查覆盖标量身份集合独立枚举、相同使用量但不同驻留、k变化、batch复用、dtype与假设字节数、非法shape/选择/字节数。原router更新、Attention/缓存、KV结果未改。

独立审校子代理又用d≠h和非连续张量/索引复核：d3/E5/h4/k2得到195/87，d5/E4/h3/k3得到200/155，d1/E7/h2/k4得到49/31；明确批内参数并集不能用每token数直接乘batch。细节见`llama-resume-parameter-review.md`，未发现阻塞问题。

## 实际验证

`research/llama-resume-repair-validate.py`运行结果在`llama-resume-repair-validation/validation.json`：

- Lab45 21项与Lab46 25项全部通过。
- 新参考结果与异工作目录生成的完整JSON逐字节相同。
- 向同一路径再次运行，FileExistsError且原输出未变。
- 新Lab46结果的全部旧观测字段与旧版逐结构一致，差异只有代码SHA和新增参数账。
- 旧Lab45/46全部结果、Lab45算法源码、27文件冻结包、7份修改前归档与来源SHA均核对通过。

Lab46 reference-v2 SHA：`5a8276731694164543ab1e026ec656b8ea864ce65360fdc953e97a2ed763f4a1`。

`research/llama-resume-drafts-check.py`最终本轮运行输出为`llama-resume-drafts-validation-v3/validation.json`：

- Llama2的1个、CodeLlama的2个Python块实际执行，stdout逐字匹配正文。
- 数值复算包括SFT两种平均、人评三种胜率、名义token预算、RoPE四对频率和组合抽样pass@2。
- 实际使用MarkdownIt与站点的KaTeX插件/transformer渲染四稿，41+60+51+46=198个公式全部对应HTML，没有只对原始公式做正则检查。
- 四稿24个details答案配对完整。正文内部链接只允许既有页面或本批明确规划的Llama目标；前向链接仍待最终六稿并站后完成。没有代替浏览器、移动端、全站catalog或部署验收。

修改后四稿SHA：

| 草稿 | SHA-256 |
|---|---|
| llama-supervision.md | `6cc68dfefdccc46ff011c1694dfc93dceb4bad6fecf0a952d0f52fa38dafffac` |
| llama-routing.md | `a207aa70b125da14193af9060b96d47d183438141524fb7597ddf6af4b655bbf` |
| papers/llama-2.md | `bfdc1f6a6c885a465e522188a8bbeb7a081dfa94d1499f5b91953f26ec999bc4` |
| papers/code-llama.md | `ad6caafad7221bc817b75b3937fbeaaba9f2c6c893121b8850c73a542b31f9c4` |

## 写作实际回核范围

继续沿用已核51源/244页冻结阅读包，不重新申报全文。主写代理本批直接阅读Llama2固定v2物理p6、9、11、13、14的全部TXT，前次接续已读p15—16并看p16PNG；附录核查另委托独立子代理。前期研究笔记读取范围见`llama-resume-design.md`。

CodeLlama主写代理本批直接读固定v3物理p3—6、11—12、28、30、33的全部TXT，实际查看p4/28/33 PNG；完整读取固定tokenizer.py；generation.py读取text_infilling所在241—294和391—545（含补全格式、70B对话协议片段），不是本代理本批完整仓库通读。未读取真实tokenizer二进制、权重或运行上游模型。

独立子代理的具体原文、PNG、源码范围分别写在`llama-resume-llama2-appendix.md`、`llama-resume-llama2-editor.md`与CodeLlama最终编辑记录中，不能把协作阅读再次算为主写代理全文重读。

Llama2稿经独立审校后修复：省略号转义；PPO代理目标明确最大化/最小化负号；logit的严格(0,1)定义域。margin、GAtt三阶段、20轮且小于4048 token的测试边界、不同人评组长度/分母均核清。

CodeLlama审校建议已采纳：表2解码协议仅归作者自家模型，外部结果没有统一重跑；N=200仅归附录C的7/13/34B消融，不替70B补未知；p3多处1T与图8的500B保持来源冲突；425/40/35B只是按比例分配名义预算的条件换算。最终签收记录另附，旧静态检查v1/v2不冒充最终稿。

## 留给下一步的范围

本批没有新FIM独立Lab，正文两个标准库片段只做机制示范；没有完整PPO、CodeLlama训练或模型能力实测。L4受限配置仍未知，不属于本批修补问题。

Root已另外完成history与LLaMA1两稿；接下来本代理获准续写Llama4与Herd两篇，使用新的`llama-final-*`证据前缀。本文件只交接当前Lab修补及两篇论文，不将后续两稿或六稿整体验收写成已经完成。

CodeLlama最终签收已完成：`llama-resume-code-llama-editor.md`确认上述最终SHA通过。独立审校者实际读9页TXT、8页PNG及限定源码，运行两个Python块并抽取固定`infilling_prompt_tokens`验证PSM/SPM调用顺序；四处协议/预算修订均关闭，无剩余阻塞项。本批文件随后停止修改。
