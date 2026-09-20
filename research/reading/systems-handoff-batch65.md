# 第65批：Self-LLM项目README中的训练教程

完整读5篇：Chat-嬛嬛6776字符、AMchat11404、数字生命8439、SpatialLM3926、天机23915（3分页）。全部正文代码/输出已读，图片/外部脚本与框架未扩大。台账systems-batch65-self-readmes.jsonl。

累计1512记录/553独立全文；2854下载SHA均过；剩1584（P2=1091/P3=493）。P3中这些README实际为教学正文，已按内容归入独立教程；原P1清空不等于全文结束。

本书可用：教师造数长提示与学生真实短输入不同；枚举角色场景需过滤不适配组合；用checkpoint/adapter/merge分清训练产物；0.5B/1B点云专用模型须把SLAM、点云编码器和语言底座分开。

具体静态疑点：天机temperature放message内而非create顶层，一轮504组合后才持久化，不是每条完成即保存；3epoch配置与一轮过目不忘建议矛盾，24GB和双80GB不能泛化。数字生命clean_content未定义/system覆盖被注释但文字还说生效，JS代码有#注释；loss太平/温度.9不是能力或过拟合证明。AMchat只有两题生成钩子，无独立测试；Chat-嬛嬛一条角色输出与获奖量不是泛化评测。均未跑原模型/API，无外部平台审计。

插入easy-vibe最后正文已完成，证据位于easy-vibe-final-style-reading.jsonl、-progress.json、-notes.md；其记录独立，不计本组1512条，root可据此整合195篇完成范围。未改原台账。

继续本组P2/P3剩余正文归类与配套源码；无本批打开未读完文件。
