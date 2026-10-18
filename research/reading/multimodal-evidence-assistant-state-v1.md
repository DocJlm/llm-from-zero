# 1618持久审核、笔记与回执：源码接入及实际故障检查

2026-10-19，父1ebffc0ca99437ac750549162764bfb6b0b32ceb。0f87f9确认初始干净和active Goal，上一轮与本轮progress。f80f81先核新持久文件路径未占用再写合同，不覆盖旧1607或已冻结A/packet代码。全书范围保持。

## 真实复用与存储

0f87f9读旧Lab96 Store217行、jsonio124行全文及Runtime1—96，ab564f定位旧CLI任务创建，b60df4读update_policy采用实现；不称通读所有旧应用。legacy_bridge_v1固定store.py SHA315ea409812f7d47fe00341eec4c948f3f9b78f2de9aa8b13809f4e8124860b7、jsonio.py SHA0e5820593b4bb680ad4ec0d17c4aa5550a505039a634f538b4af7a8c53bd96f9，实际导入未改旧模块并核加载位置。

WORKSPACE_CONTRACT_V1先于实现。Workspace复用真实Store的写锁、事务与snapshot，在同一app.sqlite3中增加mm_records/mm_heads/mm_blobs。任务和actor/全局review/write开关读取旧表；扩展媒体允许范围、当前head、不可变候选/审核/笔记/回执和BLOB在新表，旧表白名单不改。packet_v3仅把catalog/view字节读取抽成接口，以便SQLiteBundle与文件版复用原定位、包和候选规则；旧packet_v1/v2保持。

实际实现enable、adopt、access、prepare、submit、review、save、operation、attempt、note与media读取。UUID来自真实运行；候选和审核是明确作者输入，不是假模型结果。note/head/回执同事务，保存时重核当前源与完整机械条件。允许保存unreviewed/unsupported学习记录，但快照不升级；后审不回填旧笔记。原体BLOB逐字节保留，坏UTF-8的preview为null且另有Base64。

## 首轮42项及真实进程退出

aa238d启动session68906，38f007确认已终止exit0，首次矩阵完整42项通过，results/workspace-first-v1保留报告、代码/合同副本、导入副本、实际数据库及故障副本/CLI输出。0c49de读保存报告42项状态及关键故障结果。它不是旧Lab96验证结果的转述。

| 观察 | 实际结果 |
| --- | --- |
| 真实旧Runtime初始化和任务，再enable扩展 | 旧任务可用，旧Runtime仍能列任务 |
| 导入原件、十视图文件/SQLite解析与字节对照 | 全部等价；外部导入副本被改坏后仍读到原5666B PNG |
| prepare/submit/save同ID同请求 | 返回原回执；不另生packet或修订 |
| 审核与保存 | 旧unreviewed快照不回填，下一版supported；明确unsupported控制也如实保存 |
| 旧/新写者共享锁 | 实际旧写者workspace_busy，旧只读进程仍列任务 |
| 真实读取事务阻挡DELETE模式COMMIT | 存储层回滚，transaction_not_committed/outcome=not_committed；笔记与回执均无提交记录 |
| COMMIT前子进程退出73 | 重开前有journal；恢复后note_count0、原回执not_found |
| COMMIT后、返回前退出74 | 重开原回执committed、笔记修订1；同原请求再试得到相同回执，修订仍1 |
| 撤权/换版/重新导入 | 内容与摘要隐藏；仍授权的旧记录historical；旧候选新保存拒绝；同bundle重导不自动恢复撤权 |
| 坏候选/资料与全局开关 | 拒绝候选仍保存原体但不可存笔记；旧write/review开关生效；损坏副本BLOB/JSON摘要拒绝 |

两个崩溃点只在workspace_fault_actor_v1.py检查器中包装事务，生产JSON不能触发。所有工作库均新建在本Lab结果目录或其副本，无用户既有工作库被改。没有断电、磁盘故障、跨机器或所有SQLite构建的耐久性验证。

## 14项补充与v2读取修复

f18524补充14项首次通过，未重跑首轮42：状态/审核版本冲突、重复/bool索引、unknown快照、零主张理由/not_applicable、坏UTF-8原体、只读不写、旧表全部记录摘要一致、媒体撤权和其他owner任务拒绝。旧表不变比较发生在正常扩展操作前后；随后插入其他owner任务是明确的检查器控制，不能称已建立多用户认证。

首轮COMMIT busy检查原先只在该项直接断言回执不存在；补充用只读连接查询首次库，明确笔记head和回执均0，同时核首次库整体SHA未变。没有重复触发busy来凑检查数。

作者读回发现v1原attempt保留prepared而读取缺少单独当前阶段；非法列表note_id还会漏出SQLite ProgrammingError。e61149保留v1，workspace_v2增加读取阶段投影、note/revision/bundle/view/folder类型边界，CLI v2只改import；数据格式和正常事务逻辑不变。aff51c限定10项通过：现有已通过/已拒绝候选的读取投影、四类错误ID、重现旧ProgrammingError、实际v2 CLI结构化拒绝、首次库SHA不变。撤权分支未重复执行，保持原返回形状的代码未改。

workspace_walkthrough_v1.py提供可运行作者演示。a2c560启动session8828，581755确认exit0；12个独立CLI进程执行初始化→旧任务→enable→adopt→prepare→读取prepared→作者候选→明确作者审核→保存→重开读笔记/回执/媒体。真实ID/原请求/输出保存；这里也实际补证v2的prepared读取，未把它算进之前10项。候选和审核来源显式为author，model_runs0。

## 作者读回、正文与来源

2780c5、359124、0c49de完整读workspace_v2与当前CLI；8497f1完整读第6节及补充/读取报告所有项状态。第6节14小节讲只读/重做、同库/原件BLOB、审核覆盖/快照、修订CAS、原子回执、真实故障与未知、作用域、历史/撤权、读写锁和损坏检查。

72120e按原字节解码确认旧五节正文保持，仅扩来源和制作状态；f98e43严格静态v4通过：候选53876B/SHA79e4eaddaeb4cbb542b95d806090fe74d0377699237cd510007650f6da8ccb26，六节62小节、73公式/26显示、8来源、4图和4个JSON块。没有新增图片/听感/浏览器/正式1618或全站build，站仍244+7。

新增来源只采用SQLite Transaction2.1—2.3、Isolation回滚模式/快照段、PRAGMA synchronous EXTRA说明。Context7选段来自官方；turn891view0/1实际核COMMIT可能因读连接busy且事务仍active。没有把Isolation片段的BEGIN成功描述外推成所有后续COMMIT永不busy。6c4b05缓存三HTML，d5a582复读固定缓存采用段；manifest采集状态downloaded_not_read保持，实际范围在这里，未称全页/全站阅读。未新增论文或Datawhale通读。

## 依赖边界与下一步

8497f1实际核jsonschema4.25.1，旧pyproject声明4.26.0；3b0724单独保存环境，Python3.13.7/SQLite3.50.4/Pillow12.0.0。没有改旧声明或升级依赖。SOURCE_ENVIRONMENT_V1与requirements-source-v1明确源码检查组合；这些结果不等于遵循旧发行依赖的安装验证。后续新版包须统一依赖并做脱离源码目录安装验收。

110538核首轮55产物/代码副本及三源快照、A/旧packet/1607/原Lab96/101/104/网站均不改，PRIVATE。两个运行句柄均终止，无活进程。旧1503–1514独立审阅不复派；无新代理、模型/ASR/OCR/tokenizer/optimizer/GPU/DDP或项目依赖安装。

直接继续B原创讲解素材与真实模型适配/完整D资源设计、第7—8节，接新版Vue界面与独立打包、六题/交互、全章审校和正式1618；不能把目前源码CLI当完整应用发行。持久后端/第6节不再列待首次制作。多模态收束、第17编、家族、原文、Datawhale逐篇阅读、全书验收与完整首版公开范围全部保留。
