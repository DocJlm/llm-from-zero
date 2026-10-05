# 1512制作进度：一个任务跨几轮，靠什么接着做

## 2026-10-06：一手工程接读与八节六题设计

1511由7fc2fb提交506d66e、7f44f1成功push，823a46核工作树干净。Goal继续active；222内容+7导航，1511作者审校/生产构建/限定浏览器通过，独立复核1503–1511仍待。

112b92完整读已批准curriculum-applications；823a46读既有harness笔记与代码台账，383248/1b464d/841c6e定位Datawhale8/9旧中文阅读、图像及中英去重映射。29c826确认context工程文章曾在1502全文读过。本轮不增加唯一文章阅读数，也不把旧台账当新原文通读。

turn630view0及同批context页面用于官方定位；批量输出截断，未计完整阅读。566d6d保存当前两篇HTML与main提取，4f6e67/574ca0分别全文读13470/21342字符；后者两PNG全部标签与示例亲看。14504d取一个GIF两PNG；92bbc5/e880de核五帧并逐帧看可见UI，灰浅代码不据图算完整源读。装饰SVG、外链和SDK不计通读。ac19d5缺bs4、0d3a4f缺Pillow均在导入处失败；改用标准库HTMLParser与Windows解码，无依赖升级。

92bbc5核旧harness固定4ac18d5全部14文件SHA；58ee75/29c826实际复读七份代码/提示/依赖/许可。区分同进程初始化失败后的prompt推进与重启存在性检查；while True无全通过退出、passes真值计数、0/0混合状态、spec仅不存在时复制等问题来自该固定代码，未推断整个SDK或运行上游。

八节六题起步与Lab94合同需求见reading/application-task-state-intake-design.md，具体观察/范围见primary-notes、source-ledger和application-task-state-research-acceptance.json。摘要、原始事件、checkpoint、工具回执、资料版本与真正完成分开；拟做有限作者场景跨进程恢复，不把本地原子事务泛化为所有外部工具exactly-once。

下一步复读Datawhale8/9完整中文正文、练习及实际采用伴随代码/Notebook/图；补持久层/事务/Python采用合同，闭合Lab94全部输入并先私有提交，再实现与写1512。当前没有1512正文、Lab94目录、模型/tokenizer/API/云运行或新网站构建。来源原件仅在.references，研究台账和设计持续私有同步，全书未完成。
