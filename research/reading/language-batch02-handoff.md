# 语言组第二批交接

本批完成20个独立教学单元：llms-from-scratch-cn剩余第1章概念/数据/架构路线5篇、第4章模型组件与组装6篇、第5章预训练与采样3篇、第2—4章配套习题答案3份、第2章bonus 2份，以及post-training-of-llms的SFT理论1篇。另实际读完4.7生成文本，确认是4.6内含英文部分的中文重复，单列duplicate，不计独立正文。

累计：35个独立技术/教学单元，另2篇Happy-LLM前言/环境说明；5份仓库索引/侧栏/维护脚本有non_tutorial记录。阅读范围均写在逐篇JSONL中，未运行上游Notebook、训练代码或安装其依赖。

## 已检查

- JSONL均能解析，所有repository/path存在于本组固定提交快照；commit与manifest一致；必填笔记字段非空；没有重复阅读键。
- 对已指出存在语法问题的三个Notebook逐code单元做Python `ast.parse`，没有执行代码。
- 4.1单元40是输出文本放进code导致SyntaxError；4.2单元10/15/25/28/38同类问题；5.2单元7确认TabError，单元18训练日志也不能作为Python执行。
- 第二批更深的语义问题保存在逐篇记录：GELU/ReLU图文不符、token/position表大小颠倒、定义但未调用embedding dropout、下一token目标未按声明偏移、top-k batch广播错误等。未把这些静态发现说成实测故障。

## 下一步

llms-from-scratch-cn译稿仅到第5章5.3，保存/恢复与预训练权重加载要继续读Codes/ch05主Notebook及独立实现；第6—7章分类/指令微调、DPO和模型架构专题尚未读。练习答案中发现实现偏差，所以正文与配套源码不能只二选一。

建议接续顺序：完成第5章剩余主Notebook→GPT下载/训练/生成脚本→第6—7章训练与评测→happy-llm的Transformer、预训练与完整训练实现；再扩到base-llm、diy-llm和其他训练仓库。最新完整队列在language-remaining-queue.json；翻译/镜像差异仍需继续核对。

网站、实验代码、配置和部署未修改；尚未达成全量阅读或整书交付。
