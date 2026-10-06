# Lab94输入作者审校：实现以前固定什么

2026-10-06，作者审校，**不是独立复核**。覆盖CONTRACT、schemas、三个SQL布局、52条scenario/expectation、11份原raw、24份非法输入、三任务/五来源/九记忆/三上下文条件及18个模型run设计。无控制器、worker、模型或磁盘DB实验。

## 逐组核对及调整

719832输出全部52条预期表，作者按合同核对，而非从执行器反推期望：C01/02是p事务未提交/已提交，恢复各只新建一张卡；C03预留后尚未进体，最终d=2而body=1；C04进工具体但提交前退出，最终d=2/body=2但只一份提交效果；C05–07查持久回执后o只加一次；C08/09只恢复应用状态，不再query/dispatch；C10及T01已终态重开不扣r。R01两次预留后退出，d=3/r=2/q=2/body=1。

B01 query明确无回执之后phase回prepared，但dispatch额度耗尽，d不退；B02恢复额度0先停不query；B03扣r后query额度0；B04保存成功但final准入额度不足。U01与O02分别是持久回执不可用/工具无该能力，两者都停未知；前者q=1、后者q=0。O01正常收到live_ack可保存到应用，工具receipt数仍0。

D01同参数重复只多一次p；D02异参在准入前拒绝。J01/02/03为坏UTF8/引文/任务，p仍0。I01–03共享工具库中各两张卡/回执，主owner/task只有一张；I04已有异参seed，主worker进体后冲突，观察仍0，不能把已有seed当本次产物。

Q01/02仅损坏查询返回对象，真实工具库不改；A01/02是真实删除/漂移场景副本中的产物，必须查询后报artifact_integrity_error，不能启动时扫描全库替代授权查询。K01–04拒用坏/缺/错task缓存或重放合法旧尾部；E01–05拒绝坏权威。后者期望计数是损坏前audit，不是坏数据库当前可信值：运行结果counts必须null，已补counter_assertion区分。

V01–03当前任务/来源/权限变更在扣恢复/query以前停；V04历史终态不满足新task版本。M01只撤回私有笔记，不擅自改仍有效的来源或卡片。S01有损摘要说已完成不改变数据库；S02错误80结论引用真实计划文本，机械可提交、语义必须unsupported。W01明确revision1竞争，第二写者stale_writer，不产生第二操作；使用带身份ack的固定文件屏障，收集线程排空输出，不靠sleep猜顺序或communicate重复交互输入。

## 结构、输入和模型设计

e07569最终静态检查17组通过，Python3.13.7/jsonschema4.26.0/SQLite3.50.4；20份声明JSON文件shape、所有runtime嵌套定义、原样答案Schema及五来源投影、11raw SHA、52映射/10退出边界/启动次数上限、24非法输入、正常原答机械校验、51个可解析候选请求身份、三份SQL的内存建表语法、18设计run组合均核过。request-identities的candidate_artifact_id是候选寻址，不表示坏提议或冲突请求已产生效果。仅内存DDL建表，没有运行FK/重复seq行为或持久事务恢复；这些留正式运行。

原有F13在a55a3a意外被接受：此环境的FormatChecker没有拒绝date-time内容，不能依赖可选format实现。补明确格式pattern与真实日期解析，合同说明采用的RFC3339子集。5c4df7发现F17的../前缀先被Schema拦截，尚未测到路径层；改为raw/../../outside.bin以在允许词法范围内测试解析后的目录越界，预期仍path。69f94e首次全部通过；之后增加全文件shape、明确worker可见故障控制与模型不可见范围，719832/e07569分别复核后通过。没有实现之后改expected来制造成功。

496589创建63文件冻结后，发现重跑静态脚本会覆盖历史报告时间，破坏冻结证据身份。先保存initial freeze与当时checker原字节到research/manifests，再给checker增加“已冻结时只核63文件SHA并打印，不覆盖原报告”的输出保护。63个Lab输入字节完全未改；最终freeze记录此维护修订及旧版身份。原静态报告仍对应initial checker，不把后改脚本冒称已用于当时报告。

源材料选择、权限和模型输入边界已核：T01/T03/T04/T05/T10的doc/revision/text/SHA保持Lab93，T10不进learner输入；owner来自路由，模型JSON不能自报。模型设计保留实际/计划、未知、无资料三个问题；18run条件齐全、固定seed/model/revision/模板/token/累计上限/截止。未来额外requests.sqlite3事务与index/raw_sha衔接详见MODEL-DESIGN；未知生成消耗预留额度，raw回包先保存再准入。作者DB内model_requests_started=0不冒充未来模型计数。

## 仍未验收

当前是输入冻结门槛，不是Lab94实现验收。必须真实运行：52场景实际worker退出/重启及SQL回滚、查询/预算/效果核对；FK/重复event约束；重放不产生工具副作用；9份上下文及过滤/撤回/跨owner正反消息；W01并发屏障；完整报告/原产物身份；作者与独立复核。未来模型路线只要求完整设计，当前没有模型结果，不默认产生GPU费用。1512正文及站点接入也未开始；不重跑旧Lab或站点冒充本批验证。
