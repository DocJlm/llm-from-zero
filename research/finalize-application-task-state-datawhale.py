"""Persist this completed reading batch and the next storage-contract checkpoint."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json

root=Path(__file__).resolve().parents[1]
def record(name):
    raw=(root/name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
ledger=json.loads((root/"research/reading/application-task-state-datawhale-ledger.json").read_bytes())
assert len(ledger["records"])==12
for row in ledger["records"]:
    actual=record(row["local_path"])
    assert actual["bytes"]==row["bytes"] and actual["sha256"]==row["sha256"]
path=root/"research/application-task-state-research-acceptance.json"
accept=json.loads(path.read_bytes())
for item in accept["sources"]:
    assert item==record(item["path"])
new=[
 "research/reading/application-task-state-datawhale-ledger.json",
 "research/reading/application-task-state-datawhale-notes.md",
 "research/manifests/application-task-state-storage-acquisition.json"
]
assert not any(i["path"] in new for i in accept["sources"])
accept["sources"].extend(record(n) for n in new)
accept["updated_utc"]=datetime.now(timezone.utc).isoformat()
accept["status"]="primary_and_selected_datawhale_rereading_recorded_storage_contracts_pending"
accept["completed"].update(datawhale_chapters_full_text=2,datawhale_exercise_groups=10,
                          datawhale_selected_figures=3,datawhale_selected_companion_files=7)
accept["datawhale_scope"]="Two complete Chinese chapters and all exercises; selected7 companion files and3 diagrams. Previously read other files/images retain prior ledgers, no new unique-count increase."
accept["not_completed"]=[
 "adopted storage/transaction primary contracts: four documents acquired, scoped reading pending",
 "Lab94 complete frozen inputs and implementation","1512 full chapter","independent/final review"]
path.write_bytes((json.dumps(accept,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))

progress="""
## 2026-10-06：Datawhale两章全文与七份采用脚本接读

03f760核c5a1a5b干净，Goal active；上一轮完成1511接入和1512原文设计，是progress。c4025c/f5a732/b154b2/8d1793/3bbeeb/efe4e6连续读第八章1–2079；8e86f1/0693bc/5a3383/bd7822/7cc9c6/2185f3/e569bf连续读第九章1–2819。含全部内嵌代码/示例和十组练习的所有子问。7146f0核四个chapter8/9正文/代码目录无Notebook；不扩张为整仓库无Notebook。6cea62亲看8-3/8-4/9-3三图，其余图沿旧阅读台账。

732d1b/8562ce/cf4e54/875e87/4180e6/b73e60全文复读七份伴随脚本，共304/385/448/134/277/291/476行。c6dc70核12对象原件SHA与固定manifest一致，七Python仅AST解析通过。重要纠正：第九章正文旧主控是固定命令流，配套codebase_maintainer已使用FunctionCallAgent并注册工具；正文疑点不得扩大为配套代码没有动态调用。配套get_stats缺tool_calls导致三天脚本取值有KeyError路径；末十条历史累加计数、非JSON笔记转空、坏时间变now、共享UI状态、作者时间标签和实际timestamp等边界具体记录。

接读证据见reading/application-task-state-datawhale-{notes.md,ledger.json}。同一固定版本复读，唯一教材新增数0；没有运行上游、终端示例、Web服务、数据库、SDK、模型或API。引文/代码/截图不是本项目指令，未复制上游产品。

turn631view0–3定位SQLite事务、原子提交、PRAGMA和Python3.13 sqlite3官方文档；8b1ff3存四份完整HTML和带锚点正文提取，manifest为application-task-state-storage-acquisition.json。取得/提取不算文档通读；下批从实际采用的事务、回滚、journal_mode/synchronous、连接与提交控制小节读起。fa547b只读观测Python3.13.7/SQLite3.50.4，没有打开数据库。

下一步在这些合同核对后闭合Lab94原始输入/所有恢复预期、跨进程退出边界、有限预算与模型对照设计，先私有提交再实现。当前无1512正文/Lab94目录，无新构建/浏览器重测；222内容+7导航不变。独立与全书公开门槛仍待，Goal保持active。
"""
p=root/"research/application-task-state-progress.md"
assert "Datawhale两章全文与七份采用脚本接读" not in p.read_text(encoding="utf-8")
p.write_bytes(p.read_bytes()+progress.encode("utf-8"))
p=root/"research/implementation-log.md"
p.write_bytes(p.read_bytes()+"""
### 2026-10-06：1512相关教材与代码接读收口

Datawhale hello-agents固定版本第8/9章2079/2819行全文、十组全部练习、七采用脚本与三图本轮接读完成；12对象SHA核对，七文件只做AST解析，无上游/模型/API执行。区分正文固定流与配套FunctionCallAgent，不将统计/摘要当恢复验收。SQLite/Python四官方文档已取得，采用合同仍待范围阅读。详细见application-task-state-progress.md和datawhale-ledger/notes；Lab94输入尚未冻结，1512无正文，222+7站点和私有发布边界不变。
""".encode("utf-8"))
p=root/"HANDOFF.md";raw=p.read_bytes()
start=raw.index("> **2026-10-06续作定位**".encode("utf-8"));end=raw.index(b"\n",start)
line="> **2026-10-06续作定位**：1511已随506d66e私有同步并完成作者审校/静态/构建/限定网页验收，站点222内容+7导航，Lab93原输入与结果不变。1512现已完成两篇官方工程文章接读，以及Datawhale固定版第8/9章2079/2819行、十组练习全部子问、七采用脚本和三图的本轮接读；c6dc70核12对象SHA及七Python AST，无上游/模型/API执行，唯一教材新增0。必须区分正文固定主控与配套FunctionCallAgent，不能混用接口或恢复保证。SQLite/Python四官方文档已于8b1ff3保存到.references/application-task-state-storage，manifest见research/manifests/application-task-state-storage-acquisition.json；仅取得和锚点提取，采用小节仍待实际阅读。下一步读事务/原子提交/错误与PRAGMA/连接合同，再闭合Lab94全部输入、恢复预期和设计，先私有提交后实现。尚无1512正文/Lab94目录，不重跑旧Lab和网页。当前从research/application-task-state-progress.md、reading/application-task-state-datawhale-notes.md及research/application-task-state-research-acceptance.json继续。仓库仍PRIVATE，独立复核1503–1511及全书最终门槛未完成，Goal active，持续有意义批次commit/push，完整首版前不公开。下方迁移正文保留历史断点。"
p.write_bytes(raw[:start]+line.encode("utf-8")+b"\r"+raw[end:])
print("Recorded two full chapter rereads, seven companion files and three diagrams; next storage contracts remain unread.")
