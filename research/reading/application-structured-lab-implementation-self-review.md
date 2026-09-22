# Lab85实现作者自审与实际检查

2026-09-22。范围为本次新实现validate.py、六组测试、固定task/schema/fixture/expectations与README；这是作者自审及程序检查，不是独立代理代码审阅。

实现与设计的关键对应：

- Pairs节点与普通list分开，整份json.loads完成后才核重复；F28的尾逗号先归语法失败。duplicate检查通过后才转dict，保留F13/F14/F29证据。
- 解析器NaN回调与JSONDecodeError、资源ValueError分开捕获；1e400允许语法解析，再按finite_numbers拒绝。布尔在Schema层拒绝。
- 事件优先级保持input/error、refusal/service_error、length、内容失败、人工待核。所有输出deliverable=false；人工问题只列待核项。
- 源读取一次，快照与实际处理共享相同bytes。判题程序没有打开expectations的代码路径；测试在缺该文件的临时source副本中完成运行。
- 五个包版本与task/schema身份有明确检查。preflight发生在创建输出目录前；已有目录拒绝，源目录只允许results新子目录。
- 最后写总报告，注入第三次文件写入失败时保留前两份快照且没有报告。这个检查只覆盖该确定故障点，不声称模拟所有操作系统故障。
- 自审发现protocol_event若为list可能抛TypeError，补了先检查字符串类型，再查枚举；直接调用与源配置都加覆盖。

首次实际unittest：6组执行，5通过、1失败（chunk46f0e2，1.056秒）。失败是测试把尾逗号的错误字符硬编码为右花括号，Python3.13.7实际指向逗号。设计要求保存解析器实际坐标，并没有要求换成右括号。因此改为允许指向尾逗号或紧随的结束符，继续严格检查字符/字节偏移和行列，不改解析器返回值。

加入上述配置类型检查后完整六组重跑一次：6通过（chunk1d49b5，0.306秒）。测试含29条独立作者预期、同一正确文本配四事件、重复/转义/嵌套键、原文hash、缺expectations运行、已有目录不覆盖、注入写失败及字节/编码/深度/CLI配置条件。并非任意输入穷举。

随后唯一正式CLI运行exit0（chunkddbca1），输出results/reference-v1。29条分别为4 needs_human_review、21 content_rejected、2 incomplete、1 refused、1 service_error。逐项读回并核63个非总报告产物的字节数/SHA，全部吻合；29条deliverable=false且human_review=not_checked。总报告另存，不自含循环hash。

当前证据可以证明固定离线管线在上述范围符合预期；不能证明模型质量、后端语法支持、任意精度、全章审校、全站验收或独立代码审查。章后半仍需写作与整合。
