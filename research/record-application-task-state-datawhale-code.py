"""Bind seven actually reread companion files to the fixed Datawhale snapshot."""
from pathlib import Path
import hashlib,json,ast

root=Path(__file__).resolve().parents[1]
source=Path(".references/datawhalechina/hello-agents")
manifest=json.loads((root/"research/manifests/datawhalechina--hello-agents.json").read_bytes())
by_path={r["path"]:r for r in manifest["files"]}
entries=[
 ("code/chapter8/03_WorkingMemory_Implementation.py",304,"732d1b","Age labels do not set timestamps; capacity/TTL printouts are not boundary tests."),
 ("code/chapter8/06_Memory_Consolidation_Demo.py",385,"8562ce","Thresholds share mutable baseline; criteria uses placeholder data; metadata preservation not checked."),
 ("code/chapter8/11_Q&A_Assistant.py",448,"cf4e54","UI does route recall keywords; add/load status strings are not checked before success counters."),
 ("code/chapter9/03_note_tool_operations.py",134,"732d1b","Public responses expected as text and IDs parsed by regex; delete invocation commented."),
 ("code/chapter9/04_note_tool_integration.py",277,"875e87","Memory/RAG disabled; non-JSON notes discarded; invalid time becomes now; second call does not save."),
 ("code/chapter9/06_three_day_workflow.py",291,"4180e6","One-second days and two same-process instances do not test crash recovery; activity.tool_calls absent from provider."),
 ("code/chapter9/codebase_maintainer.py",476,"b73e60","Companion uses FunctionCallAgent, unlike chapter's fixed workflow; last-ten-history counters are not execution receipts."),
]
target=root/"research/reading/application-task-state-datawhale-ledger.json"
ledger=json.loads(target.read_bytes())
assert len(ledger["records"])==5
for path,lines,evidence,observation in entries:
    raw=(root/source/path).read_bytes()
    sha=hashlib.sha256(raw).hexdigest()
    assert sha==by_path[path]["sha256"] and len(raw)==by_path[path]["bytes"]
    text=raw.decode("utf-8")
    assert len(text.splitlines())==lines
    ast.parse(text,filename=path)
    ledger["records"].append({
        "path":path,"local_path":(source/path).as_posix(),"bytes":len(raw),"sha256":sha,
        "status":"full_selected_companion_file_reread","lines":lines,"evidence":evidence,
        "scope":"All source, comments, embedded examples/prompts and entrypoint; imported runtime not followed here.",
        "observation":observation,"prior_ledger":by_path[path].get("reading_record"),
        "syntax_check":"AST parse only, not imported or executed",
        "execution":"No SDK, tool, shell sample, database, model or Web service executed."
    })
ledger["pending"]=["storage/transaction original contracts","Lab94 frozen inputs and implementation","1512 chapter and independent/final review"]
target.write_bytes((json.dumps(ledger,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"objects":len(ledger["records"]),"chapters":2,"selected_figures":3,"companion_files":7,
                  "ast_parse_passed":7,"unique_article_increment":0,"runtime_executed":False}))
