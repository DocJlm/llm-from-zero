# Lab96／1514 独立复核补充 v2：v7 安装定点完成证据

日期：2026-10-06。审阅工作目录：D:\零基础入门大模型。

**结论：本次安装定点证据可以采信，未确认新增 P1/P2/P3 产品缺陷。** 在同一 v7 wheel 上，installed-v1 的失败选择清旧结果、installed-v2 的跨任务上下文清理／原请求恢复／BOM 复制、installed-v3 的跨任务 B 笔记更新分别有可核对证据。三次运行的范围不同，不能合并叙述成一次完整浏览器全通过。原四项问题在 followup-v1 中的源码修复结论得到这些安装证据补强；本报告关闭的是该补充审阅的待核证据项，不是全产品、完整旧矩阵、真实模型或整书验收。

唯一新增文件为本报告。原报告及 followup-v1 未修改；未改源码、旧结果、输入、HANDOFF 或其他报告；未启动浏览器、HTTP 服务、scheduler、上游系统或模型；未安装依赖、调用 GPU／付费 API、commit／push／公开／部署或再派代理。

## 1. 范围与实际阅读

本次只审用户最后交付的 v7 安装完成证据。先分出汇总与生成器、各版本原始动作／安装记录、数据检查点、截图、制品身份，再分段读取。下面“全文”仅指确实逐行展开阅读的文件；JSON 结构提取和摘要脚本不记作全文阅读。

本报告中的路径均以工作目录为根。为避免混淆，将

- I1 定义为 labs/96-assistant-delivery/results/independent-review-installed-v1；

- I2 定义为 labs/96-assistant-delivery/results/independent-review-installed-v2；

- I3 定义为 labs/96-assistant-delivery/results/independent-review-installed-v3。

| 文件／范围 | 实际阅读方式与观察 |
| --- | --- |
| research/application-review-fixes-v1/installed-acceptance.json，1–46 | 全文。明确限定为同一 v7 wheel 的分段定点修复，original_product_matrix_rerun=false；包含各版报告身份和替换／失败边界。 |
| research/accept-application-review-installed.py，1–85 | 全文。读既有证据并生成报告，不重放浏览器；第15–16、73、84行会新建报告，因此本审阅没有执行其 main。 |
| research/application-review-installed-session.py，1–119 | 全文。安装包导入约束、extract 初始数据、display 调用、浏览器顺序执行、read_note 断言及收尾完整核对。第96–100行是 B 任务／draft／annotation／revision 的关键落点。 |
| I1/report.json，1–71；I1/actions.jsonl，1–23；I1/input-identity.json，1–6；I1/helper-failure.json，1–11 | 全文。采用第19序观测；第21序错选择器失败；第22序 browser close 成功。 |
| I2/report.json，1–215；I2/actions.jsonl，1–98；I2/input-identity.json，1–6；I2/native-navigation-recovery.jsonl，1–12 | 全文。actions 分1–28、29–52、53–74、75–98读取。主序列9个失败与外部恢复另1个失败均保留，未只读成功条目。 |
| I3/report.json，1–76；I3/actions.jsonl，1–45；I3/input-identity.json，1–6 | 全文。40条编号命令连续且无失败；第42行 save_check_passed；第44行 HTTP／scheduler 关闭。 |
| I1/I2/I3/setup.json，各1–25；installed-cli-display.txt，各1–22 | 全文展开；首次 Python stdout 的中文显示编码不正确，随后用 -X utf8 重读 I3 并在检查脚本中以 UTF-8核对三份文本。安装记录分别指向新的虚拟环境，pip 安装与建环境均退出0；显示已审核 supported，保存说明中性。 |
| I2/before-pending-retry.json、after-pending-retry.json、saved-b-revision-2.json、final.json | 结构化核对 attempt/request/task/top_k/status/transport_state、notes 修订，及全文件字节相等；不是1855行逐行通读。另展开 after-pending-retry 第895–932、1843–1855行，直接核原请求和实际 note revision。 |
| I3/saved-b-revision-2.json、final.json | 结构化核对全部3个 attempt 的身份／mode／transport及唯一 note；直接展开 final 第1341–1353行。没有把1353行记录标作全文阅读。 |
| labs/96-assistant-delivery/results/network-http-final/N38-raw.json | 只提取 metadata.role=generation_response 的既有原件；核 metadata 与 body_base64 及解码字节；未重审旧 N38 全部 HTTP 流程、其余矩阵或其他3个原件正文。 |
| v7 wheel、包内 package-manifest.json、清单列出的46个当前源码资源成员 | 标准库 ZipFile 只读校验长度／SHA／逐字节一致性；不是对46文件新增全文通读。 |
| 两份既有独立报告 | 原问题与此前边界为已完成历史工作；本次只取相关范围定位、报告身份并验证未变化，没有重标全章／全实验为本轮重读。 |

本次亲看4张既有本地截图，使用 view_image，未打开书站或新浏览器：

1. I1/failed-selection.png：失败提示出现，旧尝试／保存表单已撤下。

2. I2/edit-task-b-desktop-confirmed.png：B任务、空问题、top_k 3、1条历史，与第37序观测相符；编辑区不在这张截屏的可见部分，其标题依赖动作观测。

3. I2/bom-copy-desktop.png：580 B 原件、UTF-8 BOM 提示、复制成功提示及对应 SHA。

4. I3/saved-b-revision-2.png：B笔记标题、新注释、已有保存回执、review-note-b／修订2。

没有亲看其余截图；它们仅参加身份校验。未把手机截图文件名或一次 scrollWidth 测量扩张为完整移动端验收。

## 2. 制品和证据身份链

独立标准库检查从当前磁盘重算，不依赖文件名或汇总 passed 字段：

- wheel 140517 B，SHA-256：0d82e3cc827d95a06899b5409d361751c01f4fefdc0e1a649611a934bffb4a06。

- 包内 manifest SHA-256：160ec52b3a87fed735981427cf9c30b5d88b2141547e1efa916a0d1bf9b9517f。

- manifest 的46项路径互异，均满足声明长度／SHA，且与 labs/96-assistant-delivery/src/llm_study_assistant 下对应现有文件逐字节一致。manifest 是构建生成物，本次从 wheel 读取，不假定源码目录存在它。

- 汇总的 UI_source、CLI_source 身份与当前磁盘一致；没有为验收故障更改产品字节的证据。

- 三份 input-identity 的 wheel SHA一致且 application_from_source=false；actions首行均记录同一 manifest 和各自 site-packages 模块路径。setup 中的3个临时虚拟环境目录分别以 niycp72l、r8yptn_r、4059efya 结尾，两条安装命令各退出0。

- 各版 report 的 artifacts 清单覆盖该目录除 report 本身外的全部文件：7＋16＋8＝31个，字节数／SHA全部与实物一致；三份 report 的身份又与总汇总一致。没有据此声称本轮重新启动了安装环境。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| research/application-review-fixes-v1/installed-acceptance.json | 2105 | ced26894f0b16b42b9d39eb44f20136876aec2129c047d7d30d3983e35f370a0 |
| I1/report.json | 2956 | b8b94837b5e34e567ddab0c4d17c67bc01731d800c69c269ebefa391f4ce2f98 |
| I2/report.json | 9479 | 4775c2d05d98c7b13bd3705021cbdcee33499235683ff543ca82d59bd5faae81 |
| I3/report.json | 3059 | c759812541e9cce81d4f75e59b5273eecd9632c4f5705be04a91f6e96b8a3560 |
| research/application-review-installed-session.py | 7873 | 057b68213d88a155bf92ffee3d98fa8d5cf39decbdb0612e880ec432a29e4ef5 |
| research/accept-application-review-installed.py | 6627 | c9922a90aeb1950b99ba966a1c1010bf4a528ad752f1f399bcf10695653c0acd |

I3/input-identity.json:3 中的 driver SHA 与当前119行 driver 精确匹配，因此可以把它的 read_note 断言用于解释 I3 的 save_check_passed。I1、I2 的 driver SHA不同；本次没有拿当前 driver 倒推旧版所有收尾和行为都相同。

## 3. 分段采信的实际结论

### 3.1 I1：失败选择撤下旧草稿（原 P2-01）

精确证据：I1/actions.jsonl:16–20（第15–19序）。

- 先打开A的一个完成尝试，快照确有“当前尝试”和保存区域。

- 第16序给 fetch 加一次性读取故障；拦截 /api/attempts/，抛“作者复核：读取连接中断”，不是实际服务器随机断线或模型错误。

- 第17序选择另一条历史，第19序返回 attemptPanel=false、saveForm=false，并包含 connection_error。既有截图与此一致。

因此原“读新尝试失败却保留旧草稿供保存”的安装UI路径得到补证。这里只验证失败选择，迟到读取抑制、对象ID防线等仍依赖 followup-v1 的源码分析和内存异常检查，不冒称该浏览器用例覆盖所有竞态。

I1/actions.jsonl:22 的第21序误用 #query，实际输入框为 #question；第23行第22序关闭浏览器成功。I1/helper-failure.json:4–7 记录后续 checkpoint 误读 notes 表、service.close 已被调用但没有完成最终检查点。汇总 service_closed=false 表示缺少正面完成证据，不等于证明服务仍存活，也不能写成 I1 全收尾通过。

### 3.2 I2：切B清上下文，返回A用原请求恢复（原 P2-02）

精确证据：I2/actions.jsonl:18、34–38、46–55，以及 after-pending-retry.json:895–932。

- 第17序的替身先 await 原 fetch，让 /api/asks 真正提交到本地安装应用，再丢弃客户端回包并保存原 request。故障是作者明确注入的“已接收但页面未知”，不是新生成的模型响应。

- 第33–35序 focus/Enter 后等待问题框，再于第37序确认：title=B、question=""、topK="3"、historyCount=1、pendingButton=false、editorTitle=B 的已有笔记。

- 返回A后，第48序确认原ID还在：request-ad549b69-9d86-47ca-8d19-d37a43ddd56f。第49–51序实际聚焦重取按钮、Enter、等待完成。

- before/after-pending-retry 两份文件完全同字节，不只 attempt 数相同：均81153 B，SHA b845a8b4f2de278ba89e50767f96df6570c7e030f8def1adea630ff4de75d82b。共有相同4个 attempt；原 request 只对应 attempt-b0487a6cf07040b89916b345f523a982，task=review-a、mode=extract、top_k=5、status=completed，request_sha256=947f80585d7037ad1cdde699c077b6d7d33bd0ceef694f7f45398d03d5152c93。

- 返回A的表单显示默认3段，重取仍用原请求5段。这不是丢失 top_k：日志完成视图有5段材料，存储的原请求保持5。没有新增 attempt，原结果被取回。

该证据支持本次同会话按任务保留未知接收请求并恢复；不扩张为刷新／重启浏览器后持久恢复或跨设备恢复。

### 3.3 I2：BOM 原件和真实剪贴板往返（原 P3-01）

精确证据：I2/actions.jsonl:56–70（第53–67序），尤其第53序的替换代码、61序BOM观测、62–67序复制往返。

- 第53序显式替换带 ?artifact_id= 的读取结果中的 requested_artifact；其 metadata 和 body_base64 与旧 N38 的 generation_response 完全相等。它不是这次A摘录真实生成的原件，也不是重新执行 N38 HTTP 请求。

- 旧数据自身标记 authored-stub，属于协议替身／作者固定响应证据，不能作为真实模型生成或 tokenizer 准确性证据。

- 第61序原件面板首码点65279（U+FEFF），提示含UTF-8 BOM。

- 第62序 focus 真实复制按钮，第63序 Enter 激活，清空并聚焦问题框后第66序 Control+V，第67序在浏览器对粘贴内容作 TextEncoder／SHA-256。该安装用例没有用内存 clipboard 替身；它补强了前次内存测试。

- 解码输入与粘贴输出均580 B，SHA-256均110998386eca41042cc44701b2c36c4045500f1a5cf019e6ea8a76a2b9dfbc33，首字节 EF BB BF、首码点 FEFF。原 fetch 在第67序恢复。

可采信范围为此浏览器／系统剪贴板路径下这份合法UTF-8含BOM文本的保真。不是新模型／网络端到端生成验收，也不能泛化成任意二进制、所有剪贴板实现或所有操作系统的结论。

### 3.4 I2：保存扩展不通过，不能采信检查点名字

I2/actions.jsonl 的主编号序列1–92连续，非零退出共9次：11、26、77、79、81、83、84、86、88。具体为初始按钮定位失败、编辑前 query 为null、保存扩展中未到预期页面导致的等待／定位／填写／回执断言失败。

后段证据最明确：第74序快照（行77）仍在学习任务视图；第75–76序聚焦通用 nav-list 的第一个任务并按Enter；第78序快照（行81）是“复核任务B”问题页，不是 .saved-note。继续等待／填写 #annotation 的前置状态根本不成立。因此不能把最后 wrong note save binding 文案直接归因为产品把笔记写错任务。

I2/saved-b-revision-2.json 的 notes 对象实际在第1846–1848行写明 review-note-b／review-b／revision=1。本文件与 before、after、final 逐字节一致。没有第二次提交证明，截图名称 saved-b-revision-2.png 同样不能覆盖失败断言。

另有 I2/native-navigation-recovery.jsonl:1–12：11条前置操作成功至B编辑页，第12行填写时连接被拒绝（10061，5 retries）。它是**主92条之外的12条恢复操作，其中1条失败**。所以“9次失败”只用于主 actions，合并两份日志实际可见10个非零动作。报告本身已把恢复日志单独列出且声明失败，不是发现作者隐去第10个错误。跨文件缺少统一时间戳，不能独立复原每一次交错的先后；主日志关闭成功与恢复连接拒绝和用户说明相容，但本报告不把“精确并发交错因果”冒充额外复现实验。

这些是验收控制器／选择器及前置状态失败，足以否决 I2 保存扩展的成功声明；目前没有据此确认新增产品缺陷。保留这些失败，不从报告分母删除。

### 3.5 I3：实际跨任务 B 更新及落库断言完成

精确证据：

- I3/actions.jsonl:18–31（第17–30序）：在A填写未提交的问题，顺序进入笔记、B已存笔记、修改；第30序确认B任务、空问题、B编辑标题。

- I3/actions.jsonl:32–38（第31–37序）：填写新注释，focus保存按钮、Enter、等待 .receipt，快照与eval显示 review-note-b／修订2，截图亦吻合。

- research/application-review-installed-session.py:95–100：在检查点后调用 app.read_note('review-note-b')['note']，断言 revision=2、task_id=review-b、draft_id等于种子B草稿、annotation逐字相等，然后才 emit save_check_passed。

- I3/actions.jsonl:42：对应成功记录；I3/input-identity.json:3 与当前driver哈希相同。

- I3/final.json:1342–1353：唯一笔记 review-note-b，task=review-b、revision=2、title=B 的已有笔记、origin=extract、visibility=current。

- 完整3个 attempt/request 集合仍为 review-a1、review-a2、review-b1；B草稿ID为 draft-8eddeba6b62d4b6bb4482741edf38d6c。没有因为编辑笔记再跑一次生成或摘录。

- I3/saved-b-revision-2.json 与 final.json 同字节：58032 B，SHA e8677dca9f8c4142868ebd714060ddd507c621016ce373f92dd4ec3066530675。

**保存证据有明确层次**：最终JSON的 notes 是列表元数据，不含 note 完整体的 draft_id／annotation。本报告对这两字段的采信依靠身份绑定的 driver 中 read_note 断言、执行成功记录及UI新注释共同支持，未声称自己本轮重新连接数据库调用了 read_note，也未声称 final.json 内直接保存了这两字段。

I3共有40条连续编号命令，0非零退出，浏览器errors和console输出为空。该成功仅覆盖本次单控制器跨任务编辑／保存路径，不能被写成40个独立产品案例或覆盖旧120位置。

### 3.6 安装包 CLI 显示和收尾

三份 installed-cli-display.txt 都包含旧实际 reviewed AttemptView 的 supported，以及同会话已经保存的B摘录的 not_applicable；均没有“尚未保存为笔记”，两次输出均使用“保存是单独操作；是否已提交，请查询对应操作回执或笔记。”。当前driver第64–65行实际调用安装包 display。不能从“模型候选”标签推断本次调用模型；该视图是旧输入重显。也不能声称此次重新跑了完整 console-script 命令解析矩阵。

I1/actions.jsonl:23、I2/actions.jsonl:96、I3/actions.jsonl:43 均有 close 退出0和 Browser closed。I2:97、I3:44明确 http_closed=true、scheduler_closed=true。身份匹配的I3 driver第112–114行在 service.close 后检查相应线程不再存活。I1仅保留前述有限收尾记录，不用I2/I3证明I1曾经完成检查点。

这是对这些会话的完成记录复核，不是本轮重新枚举整个系统所有浏览器／端口。用户明确仓库仍私有；本次没有访问远程仓库核可见性，也未执行任何发布动作。

## 4. P1／P2／P3结论及独立性

| 级别 | 本次新确认产品问题 | 结论 |
| --- | ---: | --- |
| P1 | 0 | 限本次完成证据范围，未发现足以构成严重产品缺陷的新证据。 |
| P2 | 0 | 不将控制器误导航、错误选择器和未满足前置状态包装成产品保存／绑定失败。 |
| P3 | 0 | 没有为已明确披露的N38替换、分段成功或有限平台范围另造缺陷。 |

此前问题状态：

- P2-01：源码与独立内存复核已通过；本次采用I1局部安装失败选择佐证。

- P2-02：源码与独立内存复核已通过；本次I2证明切任务清上下文和原请求恢复，I3补足真实B编辑保存。

- P2-03：源码／CLI异常复核已通过；安装 display 输出继续支持修正。

- P3-01：源码／内存复制复核已通过；I2补足实际按钮／系统剪贴板往返。

本审阅独立解释原始动作、数据内容、driver断言和截图，重新计算身份；并未把 root 的“passed”、截图文件名或用户概述当作唯一依据。root 的浏览器操作和产物是被审证据，审阅者本轮未重放它们。保存扩展、生成替身及未全量重跑等限制原样进入结论；未将报告内容转交另一代理复审。

## 5. 实际检查命令、结果与未审范围

实际使用：

- PowerShell Get-Content -LiteralPath <上述精确文件> -Encoding UTF8，带逐行编号和切片，分段阅读动作流及脚本；rg仅定位旧报告／N38相关行，没有称其全文阅读。

- view_image 读取第1节列出的4张PNG。

- 标准库 Python 经PowerShell here-string送入 stdin，命令形式为下面附录代码外包 @' … '@ | python -X utf8 -B -。代码不import产品、不运行生成器、不写文件、不联网、不调用模型或浏览器。

- 最终只对本报告执行新增写入，再查字节／SHA；两份旧报告身份仍保持不变。

本轮工具异常也保留：

1. 两次把多文件循环放进PowerShell的读取调用退出1且无stdout/stderr（工具chunk 66874a、91288c），不据此判断产品失败；拆分及Python读取成功。

2. 一次 Python 未指定UTF-8 stdout 显示中文乱码；加 -X utf8 后正确，磁盘文本按UTF-8解码与哈希检查均通过。

3. 自写身份检查初稿错误假定源码目录有 package-manifest.json，在读取处 FileNotFoundError（chunk e1dd57）即中止；没有写文件。改为从wheel读取实际构建清单后，同一只读检查完整退出0（chunk e965cf）。这不是产品丢资源。

4. 报告落盘两轮检查分别因尾部空行、把说明内的围栏示例计入数量而失败（chunk ab1ecb、24f331）；直接读取确认UTF-8正文完整、实际代码围栏配对、无替换字符，移除说明中的歧义示例并忽略尾部空白后检查。这是审阅者的报告校验条件错误，不是数据／产品错误。

通过结果：46个源码资源等于wheel清单；31个目录产物身份、3份报告身份及3个安装身份链一致；主序列22／92／40条，失败1／9／0条；另恢复12条失败1条；I2前后4attempt同字节、原ID／top_k5不变；N38替换体和原文件完全相同、原生复制580B及SHA一致；I3最终3attempt1note且revision2、driver绑定正确；各会话browser close记录成立，I2/I3服务关闭成立。

未审／未做：

- 未重复1514章、六题、15运行模块及合同全文审阅；既有全文阅读状态仍留原报告。

- 未重跑旧112／120案例位置、构建、安装、doctor、测试矩阵、VitePress书站验收或任何模型／tokenizer／生成HTTP实验。

- 未复原I1/I2历史driver字节全文，未为I1补做服务存活检查；没有把其收尾不足悄悄改为已证。

- 未从已结束的临时环境重新导出完整NoteView；I3 draft与annotation采用身份匹配driver断言证据，最终JSON仅含notes元数据。

- 未验证其它浏览器／操作系统剪贴板、更多移动端或所有UI竞态；未远程检查仓库私有状态。

- 本次授权的“补核这些完成证据”无剩余待办。完整新版发行／旧矩阵全重跑／真实模型验证不属于本次完成声明。

原报告保持36098 B／692e2a5b6914f144e5195faf82003652f8670a81caa0406f007ffba458f4a57f；followup-v1保持25705 B／d1ce50fdb07027c1e85fbaed4a1b4c628150c3342c62a79673efa01abafeff7e。

## 附录：本轮通过的独立只读校验代码

运行目录为 D:\零基础入门大模型。此代码是本轮实际成功执行的 stdin 内容；输出关键数值已列在正文。它核记录和字节身份，不等于新运行产品。


```python
from pathlib import Path
import base64, hashlib, json, zipfile
R=Path.cwd(); L=R/'labs/96-assistant-delivery'
read=lambda p:json.loads(p.read_bytes())
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def identity(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=sha(b))
def verify_identity(d):
 p=R/d['path'];actual=identity(p);assert all(actual[k]==d[k] for k in ('bytes','sha256')),d['path']
A=read(R/'research/application-review-fixes-v1/installed-acceptance.json')
verify_identity(A['wheel']); W=R/A['wheel']['path']
assert A['wheel']['bytes']==140517
assert A['wheel']['sha256']=='0d82e3cc827d95a06899b5409d361751c01f4fefdc0e1a649611a934bffb4a06'
with zipfile.ZipFile(W) as z:
 raw=z.read('llm_study_assistant/package-manifest.json');M=json.loads(raw)
 assert sha(raw)==A['package_manifest_sha256']=='160ec52b3a87fed735981427cf9c30b5d88b2141547e1efa916a0d1bf9b9517f'
 assert len(M['files'])==46==A['current_package_members_match_wheel']
 assert len({x['path'] for x in M['files']})==46
 for x in M['files']:
  data=z.read('llm_study_assistant/'+x['path'])
  assert data==(L/'src/llm_study_assistant'/x['path']).read_bytes()
  assert len(data)==x['bytes'] and sha(data)==x['sha256']
for key in ('UI_source','CLI_source'):verify_identity(A[key])
out={'acceptance':identity(R/'research/application-review-fixes-v1/installed-acceptance.json'),
 'wheel':identity(W),'manifest':sha(raw),'source_members_equal':46,'versions':{}}
logs={}; dirs={}
for version,count,failed in [('v1',22,[21]),('v2',92,[11,26,77,79,81,83,84,86,88]),('v3',40,[])]:
 d=L/'results'/('independent-review-installed-'+version);dirs[version]=d
 P=read(d/'report.json');verify_identity(A['evidence'][version])
 for item in P['artifacts']:verify_identity(item)
 assert {p.name for p in d.iterdir() if p.is_file() and p.name!='report.json'}=={Path(x['path']).name for x in P['artifacts']}
 lines=[json.loads(s) for s in (d/'actions.jsonl').read_text(encoding='utf-8').splitlines()]
 seq=[x for x in lines if 'sequence' in x]; nums=[x['sequence'] for x in seq]
 assert nums==list(range(1,count+1))
 assert [x['sequence'] for x in seq if x['exit_code']] == failed
 assert [x['sequence'] for x in P['helper_failures']] == failed
 assert P['commands']==count
 assert seq[-1]['command']==['close'] and seq[-1]['exit_code']==0
 assert 'Browser closed' in seq[-1]['stdout']
 assert lines[0]['models']==0 and 'site-packages' in lines[0]['module']
 assert lines[0]['package_manifest']==out['manifest']
 setup=read(d/'setup.json'); assert len(setup)==2 and all(s['exit_code']==0 for s in setup)
 inp=read(d/'input-identity.json'); assert inp['wheel_sha256']==out['wheel']['sha256'] and inp['application_from_source'] is False
 text=(d/'installed-cli-display.txt').read_text(encoding='utf-8')
 assert 'supported' in text and 'not_applicable' in text and '\u5c1a\u672a\u4fdd\u5b58' not in text
 assert text.count('\u4fdd\u5b58\u662f\u5355\u72ec\u64cd\u4f5c')==2
 closed=any(s.get('http_closed') and s.get('scheduler_closed') for s in lines)
 assert P['service_closed']==closed
 if version!='v1': assert closed
 logs[version]={s['sequence']:s for s in seq}
 out['versions'][version]={'commands':count,'main_failures':failed,'artifact_identities':len(P['artifacts']),'report':identity(d/'report.json'),'browser_closed':True,'http_scheduler_confirmed':closed}
obs=json.loads(logs['v1'][19]['stdout'])
assert not obs['attemptPanel'] and not obs['saveForm'] and 'connection_error' in obs['error']
B=read(dirs['v2']/'before-pending-retry.json');E=read(dirs['v2']/'after-pending-retry.json')
assert (dirs['v2']/'before-pending-retry.json').read_bytes()==(dirs['v2']/'after-pending-retry.json').read_bytes()
assert len(B['attempts'])==len(E['attempts'])==4
pending=json.loads(logs['v2'][48]['stdout'])
pid=pending['originalRequestId'];assert pid==pending['visibleRequestId']
def matching(v):return [x['attempt'] for x in v['attempts'] if x['attempt']['request_id']==pid]
b,e=matching(B),matching(E)
assert len(b)==len(e)==1 and b==e
assert e[0]['task_id']=='review-a' and e[0]['request']['top_k']==5 and e[0]['status']=='completed'
assert all(x['attempt']['request']['mode']=='extract' and x['attempt']['transport_state']=='not_requested' for x in E['attempts'])
cross=json.loads(logs['v2'][37]['stdout'])
assert cross['historyCount']==1 and cross['topK']=='3' and cross['question']=='' and cross['pendingButton'] is False
saved2=read(dirs['v2']/'saved-b-revision-2.json')
assert len(saved2['notes'])==1 and saved2['notes'][0]['task_id']=='review-b' and saved2['notes'][0]['revision']==1
assert saved2==E==read(dirs['v2']/'final.json')
recovery=[json.loads(s) for s in (dirs['v2']/'native-navigation-recovery.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(recovery)==12 and [i+1 for i,x in enumerate(recovery) if x['exit_code']]==[12]
injection=logs['v2'][53]['command'][1]
injected=json.loads(injection.split('window.__reviewArtifact=',1)[1].split(';window.fetch=',1)[0])
n38=next(x for x in read(L/'results/network-http-final/N38-raw.json') if x['metadata']['role']=='generation_response')
assert injected==n38
blob=base64.b64decode(injected['body_base64'],validate=True)
assert blob.startswith(b'\xef\xbb\xbf') and len(blob)==580
assert sha(blob)==injected['metadata']['sha256']=='110998386eca41042cc44701b2c36c4045500f1a5cf019e6ea8a76a2b9dfbc33'
clipboard=json.loads(logs['v2'][67]['stdout'])
assert clipboard==dict(bom=65279,bytes=580,sha256=sha(blob))
assert logs['v2'][66]['command']==['press','Control+V']
assert logs['v2'][62]['command']==['focus','.raw-panel button.secondary'] and logs['v2'][63]['command']==['press','Enter']
out['v2_retry']={'request_id':pid,'attempt_id':e[0]['attempt_id'],'top_k':e[0]['request']['top_k'],'before_after_identical_bytes':True,'attempts':4,'note_actual_revision':saved2['notes'][0]['revision'],'external_recovery_commands':12,'external_recovery_failures':[12]}
out['native_bom']=clipboard
driver=R/'research/application-review-installed-session.py'
assert sha(driver.read_bytes())==read(dirs['v3']/'input-identity.json')['driver_sha256']
F=read(dirs['v3']/'final.json');S=read(dirs['v3']/'saved-b-revision-2.json')
assert F==S and len(F['notes'])==1 and len(F['attempts'])==3
note=F['notes'][0];assert note['task_id']=='review-b' and note['revision']==2 and note['note_id']=='review-note-b'
views=F['attempts']; assert {x['attempt']['request_id'] for x in views}=={'review-a1','review-a2','review-b1'}
assert all(x['attempt']['request']['mode']=='extract' and x['attempt']['transport_state']=='not_requested' for x in views)
source_b=next(x for x in views if x['attempt']['request_id']=='review-b1')
assert source_b['draft']['draft_id']==source_b['attempt']['draft_id']
out['v3_save']={'driver':identity(driver),'final':identity(dirs['v3']/'final.json'),'note':note,'source_draft_id':source_b['draft']['draft_id'],'attempts':3,'notes':1,'note_body_assertions':'matched driver lines96-100 + save_check_passed log; final JSON has note summary only'}
out['generator']=identity(R/'research/accept-application-review-installed.py')
out['previous_reports']=[identity(R/'research/reading'/x) for x in ('application-delivery-independent-review.md','application-delivery-independent-review-followup-v1.md')]
print(json.dumps(out,ensure_ascii=False,indent=2))

```

