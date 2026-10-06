"""Bind the actually read storage sections and a separate bounded API probe."""
from pathlib import Path
import json,hashlib

root=Path(__file__).resolve().parents[1]
def identity(name):
    raw=(root/name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
manifest=json.loads((root/"research/manifests/application-task-state-storage-acquisition.json").read_bytes())
scopes=[
 ("full_page_text_read",None,["bae634"],"Transaction states, writer exclusion, busy commit and explicit rollback; syntax pixels/external links not read."),
 ("selected_sections_text_read",[[75,247],[248,635],[894,939],[1205,1340]],["6669d8","7847fb","f21bea"],"Atomic commit sections1-4,6.3,9 only; diagrams and other sections unread."),
 ("selected_entries_text_read",[[433,452],[951,984],[1298,1400],[2102,2234]],["d432ce"],"Entire busy_timeout,foreign_keys,journal_mode,synchronous entries; remaining PRAGMAs unread."),
 ("selected_entries_text_read",[[502,736],[1344,1403],[2851,2926],[5100,5196],[5712,5897]],["aaa819","7db3e1"],"connect,commit,rollback,close,autocommit,in_transaction,context manager and full transaction-control sections; page remainder unread.")
]
records=[]
for source,(status,ranges,evidence,scope) in zip(manifest["records"],scopes):
    for item in source["files"]:assert item==identity(item["path"])
    if ranges is None:
        ranges=[[1,len((root/source["files"][1]["path"]).read_text(encoding="utf-8").splitlines())]]
    records.append({**source,"reading_status":status,"read_ranges_in_body_text":ranges,
                    "evidence":evidence,"scope":scope,"note":"Specific reading scope replaces acquisition-time status for this record only."})
probe=json.loads((root/"research/application-task-state-storage-probe.json").read_bytes())
assert probe["status"]=="five_scoped_contract_probes_passed"
assert probe["database"]==identity(probe["database"]["path"])
assert probe["source"]["sha256"]==identity(probe["source"]["path"])["sha256"]
result={"date":"2026-10-06","records":records,
        "notes":identity("research/reading/application-task-state-storage-notes.md"),
        "probe":identity("research/application-task-state-storage-probe.json"),
        "probe_scope":"Five local connection/transaction probes, not Lab94 or process/power-loss recovery.",
        "remaining":["Lab94 frozen complete inputs and expected recovery outcomes","Lab94 implementation and formal run","1512 full chapter and independent/final review"]}
target=root/"research/reading/application-task-state-storage-ledger.json"
with target.open("xb") as f:f.write((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"bound_source_documents":len(records),"source_files":8,"probe_groups":5,"lab94_execution":False}))
