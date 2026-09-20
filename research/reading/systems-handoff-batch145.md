# 第144–145批：角色游戏、短项目余项与保存结果

共27来源完成，当前2389记录/595独立全文，3043下载SHA全通过，剩711=P2 283/P3 428。图片/外部插件仍有缺口，全语料未完成。

第144批afei-GuessWhoAmI 13份P2清空：README、7非空Python+空入口、依赖、JS、HTML、启动脚本。8 Python AST包括空文件通过，未导入/执行。搜索只拿首条300字符生成3提示，聊天system只传bio且禁工具，不能说角色所有回答由搜索支撑；名字/提示解析没有事实与泄漏校验。文字随机seed不是采样seed且无去重集合。次数/结束是普通程序；语义判断startswith“是”并非严格枚举。前端loading定时轮播非后台遥测，HTML称distillation但没有训练。证据systems-guesswho-static-evidence.json。

第145批14来源：EmailDigest配置/依赖、GiftGenius README/输入/依赖/保存结果、FinReport README/依赖、roleplay依赖/代码、historyReview四份Web余项。三个Python AST通过，两个JSON配置/输入解析。Gift/FinReport第53批Notebook已有完整记录，本批仅交叉引用没有重计。

对本书具体价值：
- Gift README称正则从根源消除价格幻觉，但保存表第二行标题240W/理由65W内部口径不同；正则数值存在不证明商品/链接/文案匹配。保存529/599若对应200–500输入则越原预算，但没有run-id，不断言它确来自该输入；第53批代码上限×1.2可放宽到600。无产品查询/购买建议。
- FinReport功能描述与第53批作者保存的工具失败轨迹须分清，不能把生成报告当工具成功。
- 直接OpenAI客户端角色程序重发history，没有训练、工具、检索；失败后用户消息仍留history但错误回复不记入，说明界面与模型上下文可能不同。
- historyReview用服务器阶段事件显示进度，与猜人物定时动画不同；合法温度0在parseFloat(x)||默认中被替换，functions内独立JS值已证实。SSE只有LF单data解析是兼容边界，未假装复现断流问题。

本轮未运行上游、邮件/金融/搜索/API/模型/前端，不访问作品/商品外链或图片，不扩业务/安全审计。继续原P2/P3。
