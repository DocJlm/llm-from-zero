# 1111《强化学习训练的算力花在哪里》交接

2026-09-20。完整作者候选封版，root已报告全文与有限原段/纸面算术审阅无实质错误；正式接入、手机/桌面和全站验收待root进行。没有修改docs、labs、Git或旧冻结包。

## 正文与状态

- `research/reading/rl-resources-course-1111.md`
- ID `course-rl-resource-costs`，order1111，建议`/zh-cn/course/11-reinforcement/rl-resource-costs`
- SHA256 `7ca64be8167195976f3f6aca53a4575d0663dcd367f363d060d7dfd4091f6556`
- 53871字节；13526个汉字；11节、6完整解答、77公式、1 Mermaid。

内容按一轮8题×4回答组织，区分角色与物理副本，按真实长度/shift/padding、权重/梯度/Adam/激活/KV/记录分账，再讲同设备交替、分离引擎、异步与真实行为概率、评分和恢复成本。1B/7B/LoRA均有精度和驻留假设；共驻载荷表不冒充所有阶段同时峰值，另给按时间max的公式与阶段表。没有critic不等于没有生成/评分成本，checkpoint共享不证明物理共享。Lab65只引用已批准设计，不预测实际运行结果。

## 核查入口与失败保留

`rl-resources-course-static.json`记录一次真实Markdown/严格KaTeX检查：77公式、6答案、8正文内链通过；0Python代码块、0模型运行。Mermaid仅文字核箭头，没有本批浏览器渲染。

`rl-resources-course-arithmetic-corrected.json`是最终通过的作者标准库算术。总共实际执行两次：首次因手加预期312错误而失败，真实输入合计296；相应输入位置680。**输入未改**，只修正预期和输出路径后一次通过，没有第三次运行。原脚本`arithmetic-first.py`、原计划`arithmetic-plan-before-correction.md`、原失败`arithmetic.json`仍在，不覆盖原结果。失败发生在长度检查处，后续算术尚未执行；本次不是运行模型追分。

`rl-resources-course-reading.md`逐项说明公式/数字出处、已读范围与未测边界。工程缓存只有4个文本，固定verl commit `f3d9b56e789c39a06c4b87cc367bae02bac9102b`；249行worker文档全文、两文档1—260/1—121片段、源码398—430/452—502/534—839。未读其中SVG和后半速度数据，不引用框架加速成绩，不审计整个库、不执行上游。

## 最终一次清单

`rl-resources-course-freeze.json`核本批15项产物（清单不自哈希）；sources.json另有12条本地来源/继承/静态依赖和固定上游身份。快照只在获授权的`.references/rl-resources-course/`，不提交。

```text
.venv/Scripts/python.exe -B -X utf8 research/reading/rl-resources-course-freeze.py verify
.venv/Scripts/python.exe -B -X utf8 research/reading/rl-resources-course-freeze.py verify --with-sources
```

这是哈希读取，不会重跑算术、模型或上游程序。来源中有会随制作继续变化的本地课程设计与计划；可选源验证反映读取时身份，不要求未来正常编辑这些文件都维持原SHA。正文后续只需保留正式页与作者版差异，不为手机纯排版调整重跑算术。候选与全部作者资料现停止写入，等待root接入diff。
