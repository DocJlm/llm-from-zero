# 1302 完整候选交接

2026-09-21。状态：完整候选与作者检查已完成，待root正式接入、全站与浏览器验收。此后作者停止修改本批三文件，可作为真实候选状态私有备份；没有操作Git或部署。

## 文件身份

| 文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `research/reading/inference-prefill-decode-course-candidate.md` | 39568 | `0767ac3fcf5197b6e3d22243d2a6afa47d55097c3afb23bdebc33deac4679a4c` |
| `research/reading/inference-prefill-decode-course-author-check.md` | 11617 | `df97d97ad003d5a046e291ea9826543fbcd71f05d5714bd42577665a64e07b9a` |

本交接不将自身哈希回写自身；其最终身份在交接消息中报告。没有新增多套freeze或实验结果包。

## 交付内容

题《第一个字出现前，程序在忙什么》，`course-inference-prefill-decode`，order1302，第十三编 · 推理与端侧部署；建议正式路由`/zh-cn/course/13-inference-deployment/prefill-and-decode`。

全文638行、11节、6道完整详解。从P4/N3生成过程说明完整逻辑IDs、本轮新输入、有效KV位置数；推导同长无padding、全历史因果decoder的主要线性层、理想因果/方形attention core、词表投影；给出明确为假想的两层小形状账与选定接口Roofline预算。进一步解释权重复用、历史KV读取、batch条件、TTFT/ITL/可见文本块边界。

读者操作仅为打开已有Lab43 README/config/report，核分块3+2+1+1的长度与保存形状；旧浮点比较明确为既有实验引用。没有将`verify_saved.py`误称为零数值重算入口，也没有写模型或速度新成绩。

## 实际检查

- 135/135公式实际Markdown/KaTeX渲染通过：30显示、105行内；strict单公式检查通过。
- 6道详解开闭完整，4个text代码块，无缺少环境的可执行API示例。
- 5个正文链接对应已有正式文件，3个先修路径与id匹配。1301第一先修由root整批接入时加入；没有先放尚不存在的1303/1305路径。
- 作者手核Q/K/V/O与FFN参数、线性与core对照、词表投影、KV字节、Roofline单位和时间指标；具体条件与计算列在author-check。
- 原静态132/135失败原因是三处公式闭合符后紧接ms；只加单位前空格后完整检查通过。正文中生成/实验条件的“合同”已替换成自然说法；其余最后修订明确全历史因果条件以及方形core的两次矩阵乘法口径。
- 本轮0模型、0矩阵/attention/仿真、0Torch、0采样/训练/性能、0旧Lab重跑、0权重/GPU/付费。标准库读取与文档渲染不是数值实验。

## 阅读与待完成

author-check逐项区分本轮直接阅读、上一批完整原论文阅读与1301研究笔记继承，并列14个实际采用文件身份。当前直接读取固定Transformers输入准备/生成循环的有限片段和streamers27–230；没有宣称完整生成引擎或现代服务框架审计。

root已在写作中全文审读前一版并反馈公式显示与用语，作者最后按上述范围收尾；本交接不替root宣告最终网页接受。待root接入正式页、先修与导航、构建/手机阅读并持续私有push。原始研究、Lab43、docs、catalog和其它作者文件均未改。
