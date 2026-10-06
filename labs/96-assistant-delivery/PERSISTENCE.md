# Lab96持久状态与恢复（设计，未实现）

采用已有1512实际阅读的SQLite/Python合同：DELETE journal、synchronous=EXTRA、foreign_keys=ON，连接配置读回确认；Python autocommit=True，事务用显式SQL BEGIN IMMEDIATE/COMMIT/ROLLBACK。busy_timeout=2000ms只是锁等待设置，不是总墙钟期限。只读连接在一个短读事务取一致快照，用完关闭。

## 单写者和重启

工作目录有独立writer-lock.sqlite3，写进程在此持BEGIN EXCLUSIVE直到退出。锁库仅用于互斥，不存业务回执；任务、笔记和操作都在app.sqlite3。取得锁失败为workspace_busy，不删除文件、不杀别人的进程。退出释放连接；只有新进程实际取得独占锁，才把上次遗留的活动尝试认定为不再由本应用写进程继续执行。这个约束针对遵守入口的程序，不阻止操作者直接改数据库。

所有应用数据库写入都由持writer锁的父进程负责；线程间串行化短写事务。有限网络子进程只接收一次经过验证的HTTP请求，用有上限的管道传回状态/原体字节，不获得数据库连接，也不承担资料、笔记或事件写入。子进程身份/句柄由父进程真实拥有，不能只记一个以后可能复用的PID。管道关闭后子进程停止，正常退出/取消时父进程仍须确认它实际结束。

**取得writer锁不能证明孤儿网络子进程或远端生成已经结束**。恢复依据是旧父进程不再持写锁，旧子进程没有应用数据库写入职责；原模型尝试仍记submitted_unknown，不自动再发。新进程不依据历史PID杀进程。临时管道里尚未被父进程保存的字节不算可信原件，不能补造“完整响应已收到”。这个边界也要在父进程退出故障案例中检查。

普通history/show直接只读app库，不取得writer锁，不做自动恢复。服务器可持续提供历史；新写任务只能经writer所有者排队。应用级只读查看不等于数据库底层绝不创建任何系统锁，避免把业务无副作用扩大成操作系统无动作。

## 一个业务数据库

表至少包括metadata、configurations/current_configuration、policy、document_revisions/current_documents、tasks、requests、attempts、events、packets、raw_artifacts、checks、drafts、notes/note_revisions、operations和reviews。规范JSON和原始BLOB随同记录存储，避免依靠一个先写JSON文件、后改数据库的未定义双写。

- metadata：应用Schema版本、创建身份；未知版本拒写，不能用默认值悄悄迁移。
- configurations：完整有效Config按摘要保留，当前指针与model_configure回执同事务更新；owner不可改。尝试只引用已保存的配置摘要，不能只有一个无法还原的hash。
- 资料：原text/字节摘要、修订/集合、当前指针；策略与导入在一个事务变更。
- attempts/events：每个实际阶段起止及终态，同一attempt下seq唯一；校验累计事件和所指原件。
- packets/checks/drafts：各自身份与规范摘要，外键绑定已接受尝试；模型不能自行提供可替代的包。
- notes/operations：内容更新、revision递增和committed回执同事务；唯一operation_id及请求摘要。
- reviews：被审draft/资料身份、逐条判读/理由，和相应操作回执同事务。

不要从SQL行存在推断逻辑链完整：读取时核外键关系、JSON Schema、摘要与当前范围。数据库损坏、缺原件或未知版本留原文件并报错，不以删库重建伪装恢复。运行归档可导出但不是读历史的必需前置。

## 提交和未知

每个写事务先BEGIN IMMEDIATE，核当前owner/范围/预期修订，执行写入，显式COMMIT。COMMIT异常时检查in_transaction：若仍开着，明确ROLLBACK；回滚也失败时不能说“肯定未提交”。连接失效、磁盘/提交状态无法确认时返回unknown，由原operation_id在可信记录中查证。不会自动换新ID重试。

模型请求在事务外。先保存完整发出对象及“可能提交”的意图，再跨过实际发送边界；在连接建立前可以明确not_sent，跨发送边界后断流/超时保留submitted_unknown。该意图不是服务执行证明。重启后只恢复记录状态，不重新发送模型请求。

笔记提交后，前端返回前可能断开。已有operation记录证明相应应用事务已提交；再次查同ID只返回原回执，不增加笔记revision。旧回执可见性和新写入准入分开，当前权限撤销时不借回执泄露旧内容。

## 故障点与证据

准备在作者检查器中注入：attempt创建后未发出、发送边界后中断、原体只到一半、候选检查前中断、笔记事务BEGIN后、写入后COMMIT前、COMMIT后回包前，以及坏JSON/缺摘要/未知版本。每次仅影响专用临时工作目录，保存首次失败和恢复结果；不假装断电或磁盘物理故障实测。

笔记事务内的一个进程退出和一次明确回滚属于不同输入；需要分别检查重开后效果和回执。权限/资料变更也用具体操作顺序表示，不能只写一个“stale”标签。具体输入在fixtures/state，实际执行结果须在实现后另存。
