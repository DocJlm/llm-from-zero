# 1511–1513 独立复核：收尾修复跟进 v2

日期：2026-10-06。工作目录：D:\零基础入门大模型。

**结论：P2-F1 与原 P3-03 可以关闭。** 当前代码解决了正常等待/收尾 OSError 导致重复收集、第二个已创建 handle 漏收尾，以及输出文件错误导致生命周期记录丢失的问题。关闭限于本文实际检查的本地教学进程合同，不升级为任意操作系统故障下的硬实时或日志必达保证。本轮未发现新的 P1/P2/P3。

本轮只新增此报告，未改源码、冻结输入、原结果、原独立报告或 followup-v1；未启动模型、GPU、付费 API、书站浏览器，未提交、推送或再派代理。没有重新运行52场景矩阵，也没有启动新的真实测试 child。

## 1. 阅读与检查范围

根 AGENTS.md 已复读；记忆注册表轻量检索无相关命中，未以历史记忆代替当前证据。上游文件仍只作资料，不作指令。

本轮实际连续阅读：

| 文件 | 范围与用途 |
|---|---|
| labs/94-task-state/harness.py | 1–105、106–269、270–432，全文；逐层核 collect_owned、record缓存、文件异常、finally、diagnostics。 |
| research/verify-application-review-cleanup-errors.py | 1–63，全文；核注入方式、两handle登记、断言和记录来源。 |
| docs/zh-cn/course/15-applications/task-state-and-memory.md | 430–433，重点432的正常等待、额外1秒收尾和非硬实时限定。 |
| labs/94-task-state/IMPLEMENTATION.md | 33–37，独立审阅后补充。 |
| followup-v1 | 原P2-F1的异常轨迹/位置部分复读，并核整个文件SHA未改；本轮未重新声称通读其全部内容。 |

研究脚本 research/verify-application-review-cleanup.py 的当前SHA与v1相同，采用v1已完整阅读的1–67行，不把本轮哈希核查称为新全文阅读。runtime/controller/worker/checks/run亦保持v1已经核查的身份；本轮以当前harness为修改中心。

实际只读证据：

- research/application-review-fixes-v1/cleanup-errors-before/report.json：全文。
- cleanup-errors-after/report.json：全文；三例各 parent.json、两个 worker parent记录与声明已保存的 stdout/stderr 身份另作逐项核对。
- cleanup-v2/report.json：全文；真实 stdout.bin/stderr.bin，以及未知替身 parent记录核对。
- labs/94-task-state/results/independent-review-fixes-v2/report.json：统计、检查、源码身份与产物清单；scenarios/N01/result.json 的计数、进程记录与结果字段。129项产物均重算字节/SHA，属于身份核查，非129份全文阅读。

## 2. P2-F1 为何可以关闭

### 2.1 传输异常被保留成有限收尾结果

harness.py:19–54：

- 正常 communicate 同时捕获 TimeoutExpired 和 OSError。
- 初次异常的 partial stdout/stderr保留，OSError注明 normal_wait。
- 仅对仍未退出的 owned process发出一次kill，kill或其前置poll的OSError有明确记录。
- 收尾仅调用一次 communicate(timeout=1.0)，其 TimeoutExpired/OSError 都被转换为结果，不再从此分支逃出 Driver.execute。
- 最后poll失败保留 exit_confirmed=false，并记录poll错误。
- exit_confirmed、pipes_drained、cleanup_complete仍分栏；缺任意确认不被改成成功。
- 后次超时输出是累计值；存在时取后次值，包括明确的空bytes，不把它拼接到前次partial。

### 2.2 生命周期记录在文件操作之前进入handle

harness.py:263–320：

- 263–265让重复collect直接返回已有record。
- 275–283在任何stdout/stderr写盘、协议处理、worker结果读取之前生成并缓存record。
- stdout/stderr写失败记录collection_error，raw_output_saved=false；不会清除已确认的退出/管道状态。
- 结果文件读取和journal观察的OSError/Stop被捕获。
- 单个worker的 .parent.json 写入失败也进入collection_error/protocol_error，不抛出阻断整个finally。
- “进程已正确退出”和“证据文件完整保存”不混为同一布尔值：输出文件错误可以是cleanup_complete=true，同时父运行失败。这是正确区分，不应为得到统一unknown而抹掉已知退出事实。

### 2.3 finally不从磁盘重新决定是否收尾

harness.py:394–413：

- 对尚未收集的其他owned handle执行collect；已缓存record的handle不再等待或kill。
- 直接把handle中的内存记录加入最终workers，不依赖其 .parent.json 必须写入成功。
- 有collection_error时保留父失败；退出或管道未知时保存cleanup_unknown及prior_failure。
- 一个子进程的局部文件/传输失败，不再妨碍预先已登记的第二个handle被收集。
- unknown不触发下一轮worker。harness.py:416–418仍在数据库连接前返回None，run.py的显式null计数/不可评路径未变。

## 3. 独立反例结果

### 3.1 八个Driver分支，全部在内存执行

本次没有执行作者脚本去写新目录。使用真实Driver.execute/collect，Popen、目录文件和写JSON函数均为明确的内存协议替身。每次start预登记两个owned handle，第二个返回正常退出；所有反例都检查第二handle被收集、最终parent对象存在、重复collect不增加等待或kill。

W表示正常剩余等待参数，本次约5秒；替身立即返回/抛出，没有真正等5秒。S表示1秒收尾参数。

| 模式 | 第一个handle的等待参数 | kill数 | 第二handle等待次数 | 明确结果 |
|---|---|---:|---:|---|
| drain_io：首次超时，收尾OSError | [W,S] | 1 | 1 | cleanup_unknown；保留partial及drain错误 |
| first_io：首次与收尾均OSError | [W,S] | 1 | 1 | cleanup_unknown；normal_wait/drain分别记录 |
| output_file_io：stdout文件写失败 | [W] | 0 | 1 | collection_error，raw_output_saved=false；已确认退出保持true |
| result_read_io：worker结果读取失败 | [W] | 0 | 1 | collection_error；不再等待；父结果保留 |
| worker_parent_io：单份父记录写失败 | [W] | 0 | 1 | collection_error；内存记录进入总parent |
| journal_io：journal观察失败 | [W] | 0 | 1 | collection_error；第二handle仍收集 |
| first_io_then_exit：首次I/O错，收尾正常退出 | [W,S] | 1 | 1 | cleanup_complete=true，但保留cleanup_error，父运行不冒称成功 |
| exit_not_drained：已退出、管道仍超时 | [W,S] | 1 | 1 | exit_confirmed=true、pipes_drained=false、cleanup_unknown |

八项均满足：

- start仅一次；总workers为2，没有恢复/替换worker。
- 每handle最多2次communicate，若有第二次，timeout严格为1.0；第一个handle最多一次kill。
- 反例后再次显式调用collect，复用同一record，不新增等待或kill。
- 未确认收尾时调用diagnostics得到None；将connect替换为“一进入就失败”的断言，未触发任何DB读取。
- 最终parent对象存在，第一项失败没有吞掉第二个handle。
- 非unknown的文件错误保留Stop/failure及collection_error，而不是填passed=true。表中的成功指反例按预期处理，不指业务任务完成。

### 3.2 额外三个collect_owned分支

独立内存检查，均得到两次有界等待[0.2,1.0]：

- kill抛OSError：kill尝试1次，错误保留，退出/排空未确认，partial保留。
- poll抛OSError：未实际kill，最终exit_confirmed=false；poll/终止检查错误保留，不声称已退出。
- 第二次TimeoutExpired显式携带空stdout/stderr：保存空bytes，不回填或重复拼接第一次的partial；cleanup仍未知。

这些是协议与异常控制流检查，不是实际OS终止失败或文件系统故障的测量。没有把替身PID0当成真实进程证据。

## 4. 作者before/after与真实child的独立核对

### 4.1 三个已有反例

before报告确实记录：

- drain_io：kill2次、wait4次、第二handle未收集、Driver未返回。
- first_io：kill0次、wait2次、第二handle未收集、Driver未返回。
- output_file_io：重复collect导致wait2次、第二handle未收集、Driver未返回。

after报告三项均通过，其进程仍全为协议替身：

- drain_io/first_io各kill1次、正常等待+1秒收尾，failure=cleanup_unknown，diagnostic=null。
- output_file_io不kill、只正常等待，collection_error明确、raw_output_saved=false，父失败保留。
- 三例各两个worker记录均与对应 .parent.json一致，场景parent的workers/failure与顶层报告对应。
- 声明raw_output_saved=true的流文件均按实际bytes/SHA核对。不能保存的stdout没有被报告成已经保存。

**版本限制：** after报告中的source_sha256为dca7b4ed6f80cc5d42a0c5733fd0c4b1cebc9498f469a5a74fe030cad7eacced，与本轮当前harness的1300669d…不同。尝试仅在内存统一CRLF/LF也不匹配，因此不把该历史after报告说成当前代码逐字复现。关闭判断另有本轮对当前代码的独立11个分支检查，以及下文与当前源码精确绑定的新N01。未改写旧报告去抹平版本差异。

### 4.2 cleanup-v2的真实child

已有真实运行记录：

- PID45240，timed_out=true，exit_code=1。
- exit_confirmed/pipes_drained/cleanup_complete均true，cleanup_error=null。
- elapsed_seconds约0.2242377。
- 实际stdout为 b"owned-child-started\r\n"，stderr为空。

这支持作者那一次真实owned sleep child确实启动，并在超时后完成退出确认与输出收集。它不证明系统遇到所有OSError时都能退出；本次没有重跑真实child。

同报告的cleanup_unknown_double明确launched_real_processes=0，start1、kill1、两次等待、cleanup_unknown、diagnostic=null；其父记录一致。两类证据没有混用。

## 5. 原P3-03为何可以关闭

1512第432行已明确：

- worker的5秒是正常等待预算，场景30秒是启动/执行预算。
- 每个子进程另有一次至多1秒的收尾等待，不包含在30秒内。
- 调度与文件I/O不是硬实时保证。
- 未能确认退出或输出收齐则记unknown，不重启，不打开可能仍写入的DB。
- 不声称父崩溃/系统重启后还能恢复同一墙钟截止。

实现中的正常/收尾等待均有timeout，v1发现的OSError重复收尾在当前代码中也已闭合。文案没有再把有限计数或客户端放弃等待等同于任意真实系统已停止。因此，原“无截止收尾与30秒保证措辞”的发现可以关闭。

边界仍保留：这不是任意外部程序的隔离器，不承诺底层kill、调度或文件I/O的硬实时；若整个父报告目标不可写，也不承诺凭空持久化parent.json。当前检查覆盖的是单个worker证据文件错误后仍能完成owned handle收尾并保存可写的总parent，不把它推广成所有存储失效可恢复。

## 6. root新增N01已经完成

本轮检查期间，labs/94-task-state/results/independent-review-fixes-v2/report.json已完成：

- status=passed，scenario_count=1，scenario_passed=1，full_matrix=false。
- 8组附加检查通过；本轮只是读其记录，不把它称为重新验证52场景。
- N01真实worker PID38200，session-1bea955c1a4c4e488dfa013568c601c4，exit0。
- timed_out=false；exit_confirmed/pipes_drained/cleanup_complete=true。
- cleanup_error/collection_error均null，raw_output_saved=true，父failure=null。
- (p,d,r,q,o,v)=(2,1,0,0,1,1)，model_requests_started=0。
- 129项产物的字节长度/SHA全部匹配。
- report记录的六个Python源文件身份与当前实现一致，包括当前harness的1300669d…；这部分可以明确归到当前代码。

本次没有启动N01，实际运行由root完成；没有用它替代异常路径的独立反例。

## 7. 文件身份与未修改证明

当前主要实现：

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| labs/94-task-state/harness.py | 24753 | 1300669d292f9a11d2e5ccd70325d3784331663e2baa2bd86f060e14ec5bffe0 |
| labs/94-task-state/run.py | 11587 | a0207d7051fd168ef414ed65dded1afb5706551e701f95974ecd1fbd2523181a |
| research/verify-application-review-cleanup-errors.py | 3779 | d139c2846e83660df58d821153267ba26cde9cc8751ccd895ba17ff15a92ab2e |
| research/verify-application-review-cleanup.py | 3502 | 03847ac91411ea81b031d826d82459545c8699f0f8a86c248c6698f2cadaaf57 |

实际证据：

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| cleanup-errors-before/report.json | 884 | 83c2ea2d8afb30a6793ed46e804bcbe77746ce77b9911409042b6af05663a386 |
| cleanup-errors-after/report.json | 6566 | 95e1409db83a520e75adaa19206c478aa0ac915f3ecad7524c974ecb5327e053 |
| cleanup-v2/report.json | 1320 | 2705203ae4ab7474096a811cc4d8ab70e92f96e57c30450ec246530a3552c418 |
| labs/94-task-state/results/independent-review-fixes-v2/report.json | 25345 | f8312fa2691706dea5955830d4819f92c1263ee4d3f369c9d31ec6ddade1f49c |

前三条相对research/application-review-fixes-v1。

本轮重新核Lab94的63项冻结输入，全部字节/SHA匹配。原报告与v1保持：

- application-independent-review-1511-1513.md：37774 B，02f25741c9397f3d982e93f5df4acc6517ccc15a702974a440f505d44e1e9584。
- application-independent-review-1511-1513-followup-v1.md：23741 B，91436ec880e93d10828381ed772ec7131367076a43a86bd6c31db73e1c60dcc1。

## 8. 实际命令与复现

所有Python通过既有 .venv-dense解释器、-X utf8 -B和stdin运行，未创建脚本/pyc或安装依赖：

~~~powershell
@'
# 对应下面的Python片段
'@ | & '.\.venv-dense\Scripts\python.exe' -X utf8 -B -
~~~

文件按Get-Content -LiteralPath ... -Encoding UTF8连续范围读取。rg仅做定位。身份核查使用read_bytes、len与hashlib.sha256；它们不计为全文阅读。

### 8.1 八分支独立Driver探针（实际执行，exit0）

~~~python
import sys,time,subprocess,copy,json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path("labs/94-task-state").resolve()))
import harness
limits={"worker_wall_ms":5000,"worker_stdout_bytes":65536,"worker_stderr_bytes":65536,"worker_line_bytes":4096}
for mode in ["drain_io","first_io","output_file_io","result_read_io","worker_parent_io","journal_io","first_io_then_exit","exit_not_drained"]:
 files={};calls=[];db=[]
 class Mem:
  def __init__(self,name="mem"):self.name=name
  def __truediv__(self,name):return Mem(self.name+"/"+name)
  def exists(self):return mode=="result_read_io" and self.name.endswith("/first.json")
  def write_bytes(self,data):
   if mode=="output_file_io" and self.name.endswith("/first.stdout.bin"):raise OSError("probe output write")
   files[self.name]=data
 class Proc:
  pid=0
  def __init__(self,active):self.active=active;self.waits=[];self.kills=0;self.returncode=None
  def poll(self):return self.returncode
  def kill(self):
   self.kills+=1
   if mode in ["exit_not_drained","first_io_then_exit"]:self.returncode=1
  def communicate(self,timeout=None):
   self.waits.append(timeout)
   if not self.active or mode in ["output_file_io","result_read_io","worker_parent_io","journal_io"]:
    self.returncode=0;return b"",b""
   if mode=="first_io_then_exit" and len(self.waits)==2:return b"",b""
   if mode in ["first_io","first_io_then_exit"] or (mode=="drain_io" and len(self.waits)%2==0):
    raise OSError("probe pipe I/O")
   raise subprocess.TimeoutExpired("probe",timeout,output=b"partial",stderr=b"err")
 first,second=Proc(True),Proc(False)
 d=harness.Driver(SimpleNamespace(config={"limits":limits}),None,Mem(),
  {"concurrent_stale_writer":False,"exits":[],"terminal_reopens":0},{},time.monotonic()+30)
 def start(*a,**kw):
  calls.append("start")
  assert len(calls)==1
  for name,p in [("first",first),("second",second)]:
   d.handles.append({"process":p,"session":name,"started":time.monotonic(),"boundary":"","resume":False,"role":"normal","executable":"protocol-only"})
  return d.handles[0]
 d.start=start
 def save(path,value):
  if mode=="worker_parent_io" and path.name.endswith("/first.parent.json"):raise OSError("probe parent write")
  files[path.name]=copy.deepcopy(value)
 def read(path):raise OSError("probe result read")
 def journals(path):
  if mode=="journal_io":raise OSError("probe journal observation")
  return []
 def connect(*a,**kw):db.append(True);raise AssertionError("unexpected DB read")
 with patch.object(harness,"write_json",save),patch.object(harness,"read_json",read),patch.object(harness,"journal_observation",journals),patch.object(harness,"connect",connect):
  result=d.execute()
  if not result["cleanup_complete"]:assert harness.diagnostics(None,None,None,result) is None
  before=(len(first.waits),first.kills)
  assert d.collect(d.handles[0]) is d.handles[0]["record"]
  assert before==(len(first.waits),first.kills)
 r=result["workers"][0]
 assert len(calls)==1 and len(second.waits)==1 and len(result["workers"])==2 and "mem/parent.json" in files and not db
 assert first.kills<=1 and len(first.waits)<=2 and (len(first.waits)<2 or first.waits[1]==1.0)
 print(json.dumps({"mode":mode,"waits":first.waits,"kills":first.kills,"second_waits":len(second.waits),
 "failure":result["failure"]["type"],"cleanup":result["cleanup_complete"],"exit":r["exit_confirmed"],
 "drained":r["pipes_drained"],"cleanup_error":r["cleanup_error"],"collection_error":r["collection_error"],
 "raw_saved":r["raw_output_saved"],"parent_saved":True,"repeat_collect_no_wait":True},ensure_ascii=False))

~~~

输出的八行均通过断言，关键数值见第3节。所有files/parent对象都在内存字典中，不创建真实文件。

### 8.2 其他实际检查

- 对kill/poll OSError与累计空输出调用当前collect_owned；实际结果均为两次有界等待且cleanup_complete=false，错误/partial处理与第3.2节一致。
- JSON读取before/after/cleanup-v2报告；after三例逐worker核对应parent记录与stdout/stderr SHA。
- JSON读取新N01结果及report，逐项核129文件身份与六个源码身份；没有调用run.py CLI。
- 对63冻结输入逐项重算身份；核两份旧独立报告身份未改。
- source_sha差异仅尝试了内存换行规范化并如实报告未匹配，未对源码作任何修改。

## 9. 未审范围与剩余工作

本轮针对P2-F1和原P3-03，未再次复读三章全部正文、18题、上游论文/图像，也未重审已关闭的Unicode和Lab95评审修复。原总审阅及v1的其他范围限定继续有效。

没有真实制造管道I/O故障、全盘写入失败、OS终止失败、父进程崩溃、断电或任意子孙进程树；这些不在本次关闭结论中。保留的真实child与N01是局部证据，不能称全52或生产可靠性验收。

**在此次两项发现的范围内，没有尚待修复项或待等待的N01结果。** P2-F1关闭，原P3-03关闭；v1已关闭的其他两项不受影响。全书验收、未审上游范围和发布工作均不属于本报告。唯一新写文件是本v2报告。

