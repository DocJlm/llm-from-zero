# Lab114持久审核、笔记与操作回执合同v1

2026-10-19，执行前规格。复用Lab96实际Store的writer-lock、BEGIN IMMEDIATE、DELETE journal、synchronous EXTRA及只读snapshot，在同一app.sqlite3内增mm_records/mm_heads/mm_blobs三表；不改旧包源码、旧schema、任务和文本记录。仅可信操作者显式enable后建扩展表。不是跨用户账号系统或对有磁盘写权限者的沙箱，也不借SQLite宣称已验证断电耐久性。

## 身份与同库接入

actor和allow_review/allow_note_write来自Lab96当前config/policy，扩展不得由模型或请求自报owner。扩展的task_id必须是原tasks表里当前actor的真实任务。写者沿用旧Store全生命期锁；旧文本CLI与新扩展写者不能同时持锁。只读查看使用真实snapshot，不能因打开结果重新生成或写入。

mm_records保存有kind/id的不可变JSON原件及其SHA，INSERT重复拒绝；mm_heads只移动到已存在的(kind,id)，保留旧修订。mm_blobs按SHA保存实际媒体字节，读取重核；不能只记外部路径，避免原路径变化后笔记失去当时证据。blob单件20MiB、一次bundle唯一blob合计64MiB，库中blob合计128MiB；此为教学容量，非模型预算。旧Store不认识新表，扩展使用固定表名与参数化SQL，不修改旧模块全局白名单。

## 导入与当前资料状态

adopt_bundle接受可信本地目录、预期catalog SHA、expected_state_revision与operation_id。先在事务内核去重/预期版本，再检查四类绑定：catalog、所有资产/视图、实际媒体文件、解码元数据；原bytes作为BLOB和catalog作为不可变bundle记录在同一事务提交。已存在资产ID可在明确adopt操作中更新current_heads；新增ID默认加入允许集合，原本被撤销的既有ID不因再导入自动恢复。状态revision递增，保留旧状态。

set_access以expected_state_revision变更allowed_assets，只能引用已经登记的资产ID。current_heads由采用bundle更新，候选或页面不得直接把任意SHA声明为当前资料。两类控制操作与旧文本集合授权分开；全局review/write开关仍受旧policy约束。

SQLiteBundle以事务/读取快照中的BLOB、catalog和当前状态实现与A层相同的定位，复用原几何/时间函数。packet_v3只抽出读取catalog和view bytes接口；文件版与数据库版的正常解析结果须一致，旧v1/v2结果不改。后端模型接口仍未执行。

## 从任务到候选

prepare在真实旧任务下，用当前bundle/state与有序计划/派生文字构造packet，保存prepared attempt和packet。request身份采用扩展operation_id；同ID/相同规范请求返回原回执，不产生新packet UUID。它不是模型运行，state明确prepared。

submit_candidate接attempt_id与原body bytes（≤32768B）。由可信操作者提交的作者信封不能冒称模型返回。事务内重新核包/当前媒体，调用packet_v3机械检查，保存原body BLOB、解析结果和完成状态；每attempt只接一份候选。坏格式/引用可作为已记录的拒绝结果提交，但没有可保存草稿；想提交新候选应建立新attempt。同操作ID重试返回原回执；不同操作对同attempt再次回答拒绝。持久原体与Check是提交结果，不能把“已记录一个拒绝”说成候选通过。

## 人工审核与保存

review必须引用已机械通过的候选、expected_candidate_sha256、expected_review_revision。每条claim恰好一项人工判读，index不重不漏；verdict仅supported/partial/unsupported/unknown，reason非空。没有主张时提供独立理由并记not_applicable。审核不是运行层自动推理，不由作者评分标签代填。逐项结果与候选/packet/资料身份绑定，当前来源换版或撤权拒绝新审核。

save_note必须单独提供operation_id、attempt_id、note_id、expected_note_revision、title和annotation；新笔记revision0，更新CAS。只能保存机械通过且当前可见/版本一致的候选。允许保存未审核或明确不支持的学习记录，但保存时的review_snapshot如实为unreviewed/对应人工状态；不能悄悄写成supported。annotation是读者文字，不继承候选审核结论。后加审核不回写旧笔记修订。

note修订、head更新和操作回执在同一SQLite事务提交。没有“先写笔记、后另存回执”的窗口。若事务明确回滚才记not_committed；提交后进程退出但调用者未见回执，应先查询同operation_id。相同ID/不同规范请求报operation_conflict，不自动改ID重写。

## 读取、历史与撤权

普通读取先核旧任务归属及当前访问范围。任何已选来源撤权，整份候选/审核/笔记内容隐藏；只返回允许的对象ID、visibility=redacted等有限状态，不带原体/内容摘要。仍有权但current_heads不同则historical：可回看旧媒体/旧原答，不能冒充当前资料，也不能直接新审核或保存。完整媒体字节不靠读取外部原路径恢复。

operation receipt位于lab114.mm.v1命名空间，与旧纯文本operations命名空间不同。已提交回执查询在撤权后只给operation_id/namespace/outcome=committed及redacted，不给内容/摘要；这只确认过去的提交，不允许借它作新写入。读取历史状态不迁移笔记、不重新组包、不运行模型。

## 执行前验证

检查必须用新建的Lab96测试工作库，不能修改用户现有工作库或旧实验库。先实际Runtime初始化/创建任务，再enable扩展；旧Runtime只读仍能列该任务，旧表记录除其原本合法操作外无改动。

正常闭环：采用真实bundle→prepare→作者候选→人工审核→保存→关闭重开→查询同回执/同笔记，包含未审核先存、后审不回填旧快照、明确不支持的记录。限定反例：错误任务/owner、坏候选、重复回答、跨包SHA、审核索引缺失/重复、版本冲突、撤权/换版与历史回看、全局write/review禁用、相同ID请求冲突、不同view相同blob去重却保留slot、损坏BLOB/JSON检测。

使用独立进程在业务写入完成但COMMIT前退出，以及COMMIT成功但返回前退出；重开实际SQLite，分别证明笔记/回执同回滚和同保留。故障入口只存在检查器的包装，生产请求不得触发os._exit。实际旧/新写者并发锁和一个只读连接需核；不由旧Lab96的检查替代本次扩展执行。全部原体、数据库副本、真实退出码、期望和实际观察留存，失败不覆盖。

本批完成仍不代表可安装新版UI、真实模型/ASR/OCR适配、完整B/D设计或整章/整书验收。对应第6节新增持久流程，其后第7—8节、题解、交互、网站和全书范围保持。
