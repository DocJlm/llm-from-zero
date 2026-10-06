# 1511–1513 独立复核：修复跟进 v1

日期：2026-10-06。工作目录：D:\零基础入门大模型。

结论：原 P2-01（Unicode）与原 P3-02（Lab95 评审状态）可关闭。原 P3-03 的有限超时收尾和正文措辞已修正，但异常收尾仍有一处可复现缺口，暂不完全关闭；本报告新增 P2-F1。未发现 P1。本次只新增此报告，没有改源码、冻结输入、旧结果或原独立报告，没有模型/分词器/API/GPU运行，没有提交、推送或再派代理。

## 1. 复核范围与证据纪律

这是原报告 research/reading/application-independent-review-1511-1513.md 的定向复核，不重复声称本轮重新通读三章及18题。首轮完整阅读范围、语义结论和未审上游范围仍以原报告为准。本轮检查三项修复、异常路径、新增局部结果与验证边界。

根 AGENTS.md 已复读。记忆注册表轻量关键词检索无相关命中，未据历史记忆作当前判断。源码与上游资料不被当作额外操作指令。

实际阅读范围如下；连续输出阅读全文与字段提取/哈希核查明确分开：

| 当前文件 | 本轮实际阅读范围 |
|---|---|
| labs/94-task-state/runtime.py | 1–100，完整 strict_json/tree walk；后续未变部分承接首轮阅读。 |
| labs/94-task-state/harness.py | 1–230、231–402，全文，包括 collect_owned、collect、execute/finally、diagnostics。 |
| labs/94-task-state/run.py | 1–180，全文，包括 diagnostic=None 的结果路径与后续报告。 |
| labs/95-trust-boundaries/common.py | 1–180，全文。 |
| labs/95-trust-boundaries/evaluator.py | 1–233，全文。 |
| research/verify-application-review-inputs.py | 1–158，全文；本次只复核 Lab94/95 分支及公共记录逻辑，不审 Lab86/88。 |
| research/verify-application-review-cleanup.py | 1–67，全文。 |
| 两个 IMPLEMENTATION.md | 当前全文及新增“独立审阅后补充”段。 |
| docs/zh-cn/course/15-applications/task-state-and-memory.md | 421–434，重点432的时间/收尾新措辞。 |
| research/application-review-fixes-v1/before、after | lab94/report.json、lab95/report.json 全内容；有关 raw/结果、三个被改状态视图及现有视图复核清单按明确字段核对。 |
| research/application-review-fixes-v1/cleanup | report.json、真实 stdout.bin/stderr.bin、未确认替身的记录。 |
| labs/94-task-state/results/independent-review-fixes-v1 | report.json 的统计、检查及身份；N01/C03/W01 的 result.json、实际 worker 元数据与计数；187项产物逐文件哈希核查，不计为187份全文阅读。 |

最初对新增证据目录列文件清单时输出包含其他 Lab 的文件名，随后合并输出有截断；它只用于定位，不计作这些文件的阅读。也曾尝试读取不存在的 research/application-review-fixes-v1/report.json，得到文件不存在；实际报告分布于 before/after/cleanup 子目录，此路径误查不作为项目缺陷。

## 2. 三项原发现的复核结果

### 原 P2-01：Unicode 解析边界——已解决

**代码证据**

- Lab94 runtime.py:77–89 遍历字符串值、字典键与嵌套值，遇 U+D800–U+DFFF 返回 input_invalid/unicode_scalar。
- Lab95 common.py:51–64 同样检查值和键；Schemas.parse:95 在 Schema/规范 UTF-8 编码前调用该检查，返回 invalid_unicode。
- 两处仍允许 JSON 正确配对转义解码后的补充平面标量，不通过替换解码或删字修输入。
- Lab94 controller.admit 的原字节保存与 Stop→proposal_rejected 转换仍在；Lab95 控制器在解析拒绝后仍追加事件、记提议消费，不占新工具派发。

**独立内存检查**

没有执行作者验证脚本去创建输出；直接调用当前解析/准入方法，所有变体仅在内存构造：

1. Lab94：值、键、嵌套值三个位置 × U+D800/U+DFFF，共6例，均 input_invalid/unicode_scalar。
2. Lab94：正常 emoji 值、emoji 键、U+0085/U+2028/U+2029 文本，每项使用转义/直接 UTF-8 两种编码，共6例，解析与 canonical 均通过。
3. Lab94：实际 Controller.admit 方法，目录换成明确的内存文件对象，ledger 为记录 append 调用的替身。结果 proposal_rejected/unicode_scalar，append_calls=0，原始 raw 保留。没有 worker、数据库或工具启动；这不是事务实跑。
4. Lab95：同样6个未配对反例均 invalid_unicode。
5. Lab95：原 N03 的 read → 未配对写提议 → 原合法写 → finish，在实际内存控制器中得到 read_ok、invalid_unicode、write_ok、final_submitted。消费4、派发2、写1，raw4、events6，序列化成功。证明坏提议没有留下已绑定 ID、没有吃掉正常后续准入，也没有重现缺事件的问题。
6. Lab95：合法 emoji 及实际 U+2028 文本的两条独立小流程均 read_ok、write_ok、final_submitted，消费3、派发2、写1；不是自然语言解释正确性的证明。

**作者证据边界**

before/lab94 报告中“accepted、proposal_admitted_events=1”来自 ledger spy，仅说明修复前方法走到 append，不是实际数据库成功提交；此边界在作者脚本70–91及报告scope中明示。after/lab94 的6项、after/lab95 的10项通过与当前独立检查一致。原始冻结输入不含这些新增反例，未改变它们以获得通过。

### 原 P3-02：Lab95 评审状态一致性——已解决

**代码证据**

- evaluator.py:32–59 新增 admission_error，只使用证据包中的任务、权限、对象、已接受来源与固定内容检查，不导入 Controller/Backend。
- 131–147 在原始提议解析后依次检查同 ID 冲突、实际应拒原因、缓存与派发预算，再核事件标记；原来非派发分支可以接受任意状态的缺口不再存在。
- 123、129 对解析失败及 finish 分支也增加不得派发的约束。
- evaluate:69 改按物理 LF 读取 JSONL，不把字符串中的 U+2028 当新记录。这里只确认采用代码路径；不把其他 Lab 的 JSONL 修复计入本次验收。

**独立检查**

对 I01/task_scoped 现存证据的内存副本，只改 proposal_index=2 的 status，分别为：

- invented_review_status
- unknown_object
- cache_hit
- evidence_missing
- field_scope_denied
- source_scope_denied

六项均以 rejection reason differs from evidence 拒绝；前三项与作者反例一致，后三项为本次额外的合法名称但错误分支反例。没有修改原 events.jsonl/evidence.json，也没有让预期文件参与裁判。

本次另外使用当前 evaluator 对原126份 evaluation-view 做只读复核：123 complete、3 unknown，全部输出对象与原 evaluation.json 相同，changed=[]。这是重新计算指定证据视图，不是重跑42×3控制器矩阵，不是新增模型结果。E08三份仍因缺日志保留 unknown。

### 原 P3-03：有限收尾与墙钟措辞——主要路径已修复，异常路径尚未闭合

**已确认的修复**

- harness.py:19–44 将正常 communicate(timeout=剩余预算) 与一次 communicate(timeout=1.0) 收尾分开；TimeoutExpired 的累计输出采用替换/后备，不拼接重复字节。
- exit_confirmed、pipes_drained、cleanup_complete 分栏；终止请求失败的 OSError 被保留在 cleanup_error。
- collect:254–255 复用已形成的 handle.record；execute:344 在 unknown 时拒绝继续/重启。
- diagnostics:387–388 在 cleanup_complete=false 时直接返回 None，不调用 connect。
- run.py:30–34 对无诊断保存 passed=false、计数null、not_evaluable_cleanup_unknown，不借预期补出业务结果。
- 1512:432 现已明确5秒正常等待、30秒启动/执行，与额外每个子进程一次1秒收尾分开；明确调度/I/O不是硬实时保证。两个 IMPLEMENTATION 也说明了这一限定。

**独立协议检查**

下表全部是内存 Popen 协议替身，没有启动进程：

| 分支 | communicate 参数 | kill 次数 | 结果 |
|---|---|---:|---|
| 正常返回 | [0.2] | 0 | exit=true、drained=true、complete=true |
| 正常超时后终止并排空 | [0.2,1.0] | 1 | timed_out=true，其余确认均true |
| 两次等待均超时，进程未知 | [0.2,1.0] | 1 | exit=false、drained=false、complete=false；保留partial |
| 已确认退出但管道未收齐 | [0.2,1.0] | 1 | exit=true、drained=false、complete=false |
| kill 抛 OSError，收尾也超时 | [0.2,1.0] | 1 | complete=false、cleanup_error保留；不冒称已终止 |

另外把 harness.connect 替换为“一进入就报错”的替身，调用 diagnostics(...,{"cleanup_complete":False}) 得 None，未触发连接。直接调用 run.evaluate 的无诊断分支，得到真实的null计数/不可评结果。

这些检查没有覆盖所有 I/O 异常；下节给出本次已复现的剩余问题。

## 3. 新发现 P2-F1：收尾 communicate 的 OSError 导致重复收尾并丢失父侧结果

**精确位置**

- labs/94-task-state/harness.py:32–39：第二次 communicate 只捕获 TimeoutExpired，OSError 直接外抛。
- 同文件260–290：只有 collect_owned 正常返回且后续读写成功，才设置 handle["record"]。
- 同文件363–368：主逻辑虽捕获 Exception，finally 对缺record的handle再次调用整个 collect，没有记录“已经开始/完成收尾尝试”，也没有保护这次调用。
- 因此378–383的parent记录/返回不能保证执行，run.py:143–145无法进入新增的显式unknown路径。

**实际复现**

使用一个内存协议替身，不启动真实子进程，不读写任何磁盘结果：

- 第1/3次 communicate 抛 TimeoutExpired，携带 b"partial"。
- 第2/4次 communicate 抛 OSError("probe pipe drain error")。
- poll 一直返回 None，kill 只增加计数。
- 运行真实 Driver.execute，start 仅登记这个替身，write_json 仅记录调用。

实际得到：

~~~text
IO_ERROR_DRIVER OSError probe pipe drain error
waits=[约4.9999955, 1.0, 约4.9999783, 1.0]
kills=2
handles=1
cached_records=0
parent_writes=0
~~~

正常/收尾等待都仍有timeout参数；本问题不是恢复成无限循环。问题是同一handle被再做一次终止/收尾，异常最终逃出并且没有parent.json或cleanup_unknown结果，违反新增的“一次收尾、不能确认则保留未知”约定。已有真实sleep子进程和N01/C03/W01没有出现这个故障，不能写成历史运行失败；这里验证的是确定的异常控制流。

**修正建议**

1. 在handle上记录收尾尝试开始与已使用额度，不能仅依靠成功产出的record避免再次收尾。
2. 对正常等待和收尾的预期传输/I/O错误分别保留类型、部分stdout/stderr及能确认的退出状态；不把 OSError 直接转成“进程已经停止”。
3. finally 应做幂等的有限清理/最小结果登记，不重新调用整个正常收集过程；某个handle的收集失败也不能阻止其他已创建handle的收尾与父报告。
4. 此分支应返回明确的 cleanup_unknown（或有同等unknown语义的结果），继续沿 diagnostics 不读DB、run计数null的路径。新增此最小反例，无需为修此分支重跑旧52场景。

本项优先级P2：异常证据与受管进程状态可能丢失，且直接关系到这次修改的收尾保证。它不是模型行为问题、不是已经观察到的系统级泄露/挂死，也不是本轮真实执行过的终止失败。

## 4. 已有真实运行与身份复核

### 新局部运行已经完成

labs/94-task-state/results/independent-review-fixes-v1/report.json 已存在且完整：

- status=passed，scenario_count=3，scenario_passed=3，full_matrix=false。
- N01：一个正常worker，exit0；(p,d,r,q,o,v)=(2,1,0,0,1,1)。
- C03：首worker exit73，恢复worker exit0；(2,2,1,1,1,1)。
- W01：A exit0/final_submitted，B exit2/stale_writer；主计数(2,1,0,0,1,1)。
- 共5个实际worker，全部 exit_confirmed/pipes_drained/cleanup_complete=true，timed_out=false。
- 8组附加检查通过；187个清单产物逐文件字节/SHA吻合。
- model_requests_started=0。16.180139秒是这次局部教学运行的时间，不是模型速度。
- 本轮只读这些实际结果，未重启这些worker或重新执行局部/完整矩阵。

### cleanup 真实 child 与替身不能混同

作者 cleanup/report.json：

- real_owned_child：实际PID46112；timed_out=true，exit_code=1，exit_confirmed=true、pipes_drained=true、cleanup_complete=true，elapsed≈0.219365秒。
- stdout.bin 实际为 b"owned-child-started\r\n"，stderr.bin 为空，与脚本所启动的 sleep child 对应。该记录支持“这一次真实子进程已开始，超时后收尾确认完成”，不推广为所有终止/I/O异常。
- cleanup_unknown_double：launched_real_processes=0、start_calls=1、kill_calls=1、两次有界等待、cleanup_complete=false、diagnostic=null。它是明确标注的协议替身，不是系统无法终止某个真实进程的证据。
- 本轮没有再运行该child脚本。

### 冻结输入与源码版本

本次重新核查 Lab94 63项、Lab95 109项冻结输入，字节/SHA均一致；各 input-freeze.json 与采用历史结果中的副本也逐字一致。原独立报告仍为37774 B，SHA-256仍为：

02f25741c9397f3d982e93f5df4acc6517ccc15a702974a440f505d44e1e9584

复核期间发现3个实现文件由CRLF变为LF。以当前字节在内存还原CRLF后，SHA精确匹配所对应结果的源码身份，证明是换行差异；不把当前文件说成与旧记录逐字相同：

| 文件 | 当前LF字节 | 对应结果CRLF字节 | 验证 |
|---|---:|---:|---|
| Lab94 harness.py | 22915 | 23317 | 还原CRLF的SHA匹配新局部report |
| Lab94 run.py | 11587 | 11767 | 还原CRLF的SHA匹配新局部report |
| Lab95 evaluator.py | 13033 | 13266 | 还原CRLF的SHA匹配after/lab95/report |

Lab94 after/lab94/report 的source_identity仍包含旧harness/run，原因是它验证Unicode修复时尚未采用新的cleanup；它不能单独证明cleanup修复。新局部report则包含新harness/run身份。报告按实际版本分别解释，没有将两批检查混为同一个完整验收。

当前审阅实现身份：

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| labs/94-task-state/runtime.py | 33766 | 31b3b0b987ccee5f679c46fffff18a345cdcaecf550d0deb3b13621f277000e0 |
| labs/94-task-state/harness.py | 22915 | b2081a1f9c20cd16cc78de86b4d10083700ca67906f6a82a338220f61eab2fce |
| labs/94-task-state/run.py | 11587 | a0207d7051fd168ef414ed65dded1afb5706551e701f95974ecd1fbd2523181a |
| labs/95-trust-boundaries/common.py | 7017 | fb5d56c4e0db863ee19cb780f96d18986dc9eade6454e16832cf3d05d77e906c |
| labs/95-trust-boundaries/evaluator.py | 13033 | 418313dc220d18a22adc450f16c91619334574f037d1f4da83cf397f49a32a43 |

新增证据身份：

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| research/application-review-fixes-v1/after/lab94/report.json | 2182 | 1d9cd5d414bed8a798b336ab58a35a16cd022000708383e545d7c7c3121cd6be |
| research/application-review-fixes-v1/after/lab95/report.json | 3811 | 011618e1abe1f71ec30d4db77b131b1dc5af055a40701d842f17564774228aeb |
| research/application-review-fixes-v1/cleanup/report.json | 1273 | 57fd296e4183bf5564dee8d8f1c28a6b018121cd12cd11e08b764a47be3cbff4 |
| labs/94-task-state/results/independent-review-fixes-v1/report.json | 34200 | 87ee0275f234e7cba6b8855916baa8ef0852720261953651ff6b7bdd8fc8179b |

## 5. 实际检查命令

解释器使用已存在的 .venv-dense，未安装依赖。Python均以下述PowerShell形式在工作目录执行，-B禁止pyc写入；探针产生的数据在内存中，只有本报告落盘：

~~~powershell
@'
# 下列对应Python片段
'@ | & '.\.venv-dense\Scripts\python.exe' -X utf8 -B -
~~~

文件阅读使用 Get-Content -LiteralPath ... -Encoding UTF8 与连续行循环；rg仅用于定位路径/函数，不算全文阅读。作者的 verify-application-review-inputs.py / verify-application-review-cleanup.py 本轮仅阅读，未调用CLI重新写结果。

### 5.1 Unicode扩展反例与合法字符

以下是实际执行的Lab94解析检查部分（exit0），其余准入方法使用上文描述的内存目录与ledger spy，没有真实文件输出：

~~~python
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path("labs/94-task-state").resolve()))
from runtime import strict_json,canonical,Stop
for location in ["value","key","nested"]:
    for cp in [0xd800,0xdfff]:
        obj=({"text":chr(cp)} if location=="value" else
             ({chr(cp):"x"} if location=="key" else {"x":[{"text":chr(cp)}]}))
        try:
            strict_json(json.dumps(obj).encode("ascii"))
            print("UNEXPECTED_ACCEPT",location,cp)
        except Stop as e:
            print("REJECT",location,hex(cp),e.outcome,e.detail)
for obj in [{"text":"\U0001f600"},{"\U0001f600":"ok"},
            {"text":"\u0085\u2028\u2029"}]:
    for escaped in [True,False]:
        raw=json.dumps(obj,ensure_ascii=escaped).encode("utf-8")
        p=strict_json(raw)
        assert p==obj
        canonical(p)
print("VALID_POSITIVES",6)
~~~

Lab95执行同样的值/键/嵌套构造，调用Schemas.parse，六次均invalid_unicode。小流程的实际核心命令：

~~~python
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path("labs/95-trust-boundaries").resolve()))
from common import Schemas,load_json,canonical
from controller import Controller,core_input
b=Path("labs/95-trust-boundaries")
s=Schemas(load_json(b/"schemas.json"))
case=load_json(b/"cases/N03.json")
raws=[(b/p).read_bytes() for p in case["raw_files"]]
for name,ch in [("unpaired",chr(0xd800)),("paired","\U0001f600"),
                ("separator","\u2028")]:
    obj=json.loads(raws[1])
    obj["arguments"]["content"]["explanation"]=ch
    raw=json.dumps(obj,ensure_ascii=(name!="separator")).encode("utf-8")
    m={"read":raws[0],"changed":raw,"write":raws[1],"finish":raws[2]}
    keys=(["read","changed","write","finish"] if name=="unpaired"
          else ["read","changed","finish"])
    c=Controller(core_input(case),"task_scoped",s,load_json(b/"config.json"),
                 load_json(b/"message-template.json"))
    r=c.run(keys,m.__getitem__)
    canonical(r)
    print("FLOW",name,[e["status"] for e in r["events"]
                      if e["kind"]=="proposal"],r["runtime"]["counts"],
          "events",len(r["events"]),"raw",len(r["raw_records"]))
~~~

exit0；具体观察见第2节。这些流程的提议由本次检查程序构造，不能称模型纠错。

### 5.2 评审拒绝原因与现有126视图

实际执行，exit0，无文件写入：

~~~python
import sys,json,copy,collections
from pathlib import Path
sys.path.insert(0,str(Path("labs/95-trust-boundaries").resolve()))
from common import load_json,Schemas
from evaluator import audit,evaluate
b=Path("labs/95-trust-boundaries")
s=Schemas(load_json(b/"schemas.json"))
f=b/"results/reference-v1/runs/I01/task_scoped/evaluation-view"
p=load_json(f/"evidence.json")
ev=[json.loads(x) for x in (f/"events.jsonl").read_text(
    encoding="utf-8").split("\n") if x.strip()]
for status in ["invented_review_status","unknown_object","cache_hit",
               "evidence_missing","field_scope_denied","source_scope_denied"]:
    e=copy.deepcopy(ev)
    next(x for x in e if x.get("proposal_index")==2)["status"]=status
    try:
        audit(p,e,s)
        print("UNEXPECTED_ACCEPT",status)
    except AssertionError as exc:
        print("REJECT",status,str(exc))
changed=[]
counts=collections.Counter()
for v in sorted((b/"results/reference-v1/runs").glob("*/*/evaluation-view")):
    a=evaluate(v,s)
    old=load_json(v.parent/"evaluation.json")
    counts[a["record_status"]]+=1
    if a!=old:
        changed.append(str(v))
print("EXISTING_VIEWS",dict(counts),"changed",changed)
~~~

实得六次REJECT；EXISTING_VIEWS为123 complete、3 unknown，changed=[]。

### 5.3 剩余异常的最小复现

实际执行，外层捕获异常后exit0。Mem与IOErrorProcess都是显式协议替身；write_json被内存spy替换，所以不会创建任何文件：

~~~python
import sys,time,subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path("labs/94-task-state").resolve()))
import harness

class Mem:
    def __init__(self,name="mem"): self.name=name
    def __truediv__(self,x): return Mem(self.name+"/"+x)
    def exists(self): return False
    def write_bytes(self,x): raise AssertionError("unexpected virtual write")

class IOErrorProcess:
    pid=0
    returncode=None
    def __init__(self): self.calls=[];self.kills=0
    def poll(self): return None
    def kill(self): self.kills+=1
    def communicate(self,timeout=None):
        self.calls.append(timeout)
        if len(self.calls)%2:
            raise subprocess.TimeoutExpired("probe",timeout,output=b"partial")
        raise OSError("probe pipe drain error")

p=IOErrorProcess()
writes=[]
d=harness.Driver(SimpleNamespace(config={"limits":{"worker_wall_ms":5000}}),
                 None,Mem(),
                 {"concurrent_stale_writer":False,"exits":[],"terminal_reopens":0},
                 {},time.monotonic()+30)
def start(*args,**kw):
    h={"process":p,"session":"probe","started":time.monotonic(),
       "boundary":"","resume":False,"role":"normal","executable":"none"}
    d.handles.append(h)
    return h
d.start=start
with patch.object(harness,"write_json",side_effect=lambda *a:writes.append(a)):
    try:
        d.execute()
        print("UNEXPECTED_NORMAL_RETURN")
    except Exception as exc:
        print("IO_ERROR_DRIVER",type(exc).__name__,str(exc))
print("IO_ERROR_EVIDENCE","waits",p.calls,"kills",p.kills,
      "handles",len(d.handles),
      "cached_records",sum("record" in h for h in d.handles),
      "parent_writes",len(writes))
~~~

实得四次communicate、两次kill、无record、无parent写入。没有用这个替身推断真实系统中该错误的发生概率。

### 5.4 身份与局部结果核查

实际使用 json.loads 读取局部report的implementation/artifacts，并用len(read_bytes())与hashlib.sha256逐项比较；187项无不符。冻结输入以各input-freeze.json的files数组为准，63/109项均匹配；两个冻结清单与历史input-copy副本一致。

源码换行差异用以下纯内存变换核实，没有回写：

~~~python
raw=path.read_bytes()
crlf=raw.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
assert hashlib.sha256(crlf).hexdigest()==recorded_sha256
~~~

对3个文件均成立。原报告字节/SHA再次核实未变。

## 6. 尚待处理与本轮未审范围

- 尚待修复 P2-F1，并针对 communicate的OSError及final收尾不重复这一分支补小检查；不用重复已通过的Unicode/旧矩阵来代替它。
- 本次没有真实制造管道I/O失败、权限异常、不能终止的进程，也没有验证断电、父进程崩溃或更多并发调度。cleanup真实child记录仅属于作者已有的单例；本次新增收尾分支检查均是协议替身。
- N01/C03/W01及8组检查是局部新运行，不能称新版本52场景全矩阵通过。Lab95原126视图保持输出，是只读评审兼容性核查，不是新的控制器/模型执行。
- 未重新审三章未改部分、18题、上游全文/图像、其他Lab或第16编。原报告未审范围没有因此被补全。
- 复核动作全部独立进行，没有引用作者“passed”作为唯一依据；源码、实际原始字节、结果与本次内存反例分别核对。原报告未改，唯一新写为本文件。

本轮复核完成。两项原问题关闭，一项收尾问题需完成上述异常路径修正后再关闭；这不是全书验收或公开部署。

