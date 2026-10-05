"""Record only the article/media/code reading actually performed in this batch."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json

root=Path(__file__).resolve().parents[1]
def read(name):
    return json.loads((root/name).read_bytes())
def identity(name):
    raw=(root/name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def save(name,value):
    with (root/name).open("xb") as f:
        f.write((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
acquisition=read("research/manifests/application-task-state-acquisition.json")
figures=read("research/manifests/application-task-state-figures.json")
records=[]
for i,row in enumerate(acquisition["records"]):
    for item in row["files"]:
        assert item==identity(item["path"])
    records.append({
        "kind":"official_article","url":row["url"],"title":row["title"],"files":row["files"],
        "reading_status":"full_current_main_text_reread","unique_article_increment":0,
        "scope":f'All {row["main_characters"]} extracted main characters, including examples, captions and acknowledgements; newsletter tail shown but not adopted.',
        "evidence":"4f6e67" if i==0 else "574ca0",
        "previous_reading":"research/reading/anthropic-harness-primary.md" if i==0 else "research/reading/application-prompts-context-primary.md",
        "observation":"Persisted work artifacts and completion evidence must be checked after restart." if i==0 else "Distinguish actual per-call input from saved notes and retain sources outside compressed context.",
        "limitation":"External links and SDK runtime not read/executed in this batch; current HTML is not the publication-date byte snapshot."
    })
for row in figures["records"]:
    spec=identity(row["path"])
    assert spec["sha256"]==row["sha256"] and spec["bytes"]==row["bytes"]
    gif=row["path"].endswith(".gif")
    records.append({
        **spec,"url":row["url"],"kind":"article_animation" if gif else "article_diagram",
        "reading_status":"all_five_frame_viewports_viewed" if gif else "whole_diagram_viewed",
        "evidence":"92bbc5/e880de" if gif else "574ca0",
        "scope":"Five original-size frames; visible UI only, faded code not counted as complete source reading and scroll-hidden areas excluded." if gif else "All visible nodes, arrows and prompt examples; viewer resized2292-wide original to2048-wide.",
        "observation":"Visible new-chat/input/answer/title states do not prove persistence or crash recovery." if gif else ("Candidate context and actual selected input are distinct; tools feed future history." if row["path"].endswith("1.png") else "The color band is qualitative; no measured optimum or sample/uncertainty data."),
        "viewing_derivatives":[identity(f".references/application-task-state-sources/harness-frame-{i:02d}.png") for i in range(5)] if gif else []
    })
manifest=read("research/manifests/anthropics--claude-quickstarts--autonomous-coding.json")
all_specs={}
for row in manifest["files"]:
    name=".references/anthropics/claude-quickstarts/"+row["path"]
    spec=identity(name)
    assert spec["sha256"]==row["sha256"] and spec["bytes"]==row["bytes"]
    all_specs[row["path"]]=spec
selected={
    "autonomous-coding/agent.py":("58ee75","feature_list existence selects initialization; same-process failed initialization can advance to coding; no all-features-complete break."),
    "autonomous-coding/progress.py":("58ee75","passes uses truthiness; missing/malformed JSON share0/0; shape errors not fully caught."),
    "autonomous-coding/prompts.py":("58ee75","Implicit text encoding and copy-if-absent specification require explicit version policy."),
    "autonomous-coding/requirements.txt":("58ee75","A minimum SDK version is not a lockfile."),
    "autonomous-coding/prompts/initializer_prompt.md":("29c826","Feature count and setup instructions belong to the sample, not this project's instructions."),
    "autonomous-coding/prompts/coding_prompt.md":("29c826","Progress notes and UI checks are requested; they are not program-enforced durable completion checks."),
    "LICENSE":("29c826","Root MIT read; old note about subdirectory wording remains pending README reread.")
}
for path,(evidence,observation) in selected.items():
    spec=all_specs[path]
    records.append({**spec,"kind":"pinned_upstream_text","repository":manifest["repository"],"commit":manifest["commit"],
        "repository_path":path,"reading_status":"full_file_reread","unique_file_increment":0,
        "lines":len((root/spec["path"]).read_text(encoding="utf-8").splitlines()),
        "evidence":evidence,"observation":observation,
        "execution":"No imports, SDK runs, template commands or old security tests executed."})
ledger={"date":datetime.now(timezone.utc).isoformat(),"records":records,
        "verified_old_harness_files":14,"reread_old_harness_files":7,
        "other_old_harness_files":"Identity checked only this batch; earlier actual read ledger retained.",
        "unique_articles_increment":0,"datawhale_current_reread":False,
        "datawhale_next":["docs/chapter8/第八章 记忆与检索.md","docs/chapter9/第九章 上下文工程.md"],
        "datawhale_old_records_consulted":["research/reading/systems-batch03-agents08.jsonl","research/reading/systems-batch03-agents09.jsonl","research/reading/systems-batch202-agent-memory-context-images.jsonl","research/reading/systems-corpus-duplicate-mappings.jsonl"],
        "model_tokenizer_api_cloud_execution":False}
assert len(records)==12
save("research/reading/application-task-state-source-ledger.json",ledger)
save("research/application-task-state-research-acceptance.json",{
    "date":ledger["date"],"status":"primary_rereading_and_chapter_intake_recorded",
    "sources":[identity(n) for n in [
        "research/manifests/application-task-state-acquisition.json","research/manifests/application-task-state-figures.json",
        "research/reading/application-task-state-source-ledger.json","research/reading/application-task-state-primary-notes.md",
        "research/reading/application-task-state-intake-design.md"]],
    "completed":{"articles_current_main_reread":2,"diagrams_viewed":2,"animation_frames_viewed":5,"pinned_code_text_files_reread":7},
    "not_completed":["Datawhale8/9 current reread and adopted companion code","adopted storage/transaction primary contracts",
                     "Lab94 complete frozen inputs and implementation","1512 full chapter","independent/final review"],
    "site":{"content":222,"navigation":7,"unchanged_since_1511":True},
    "publication":"private_backup_only","goal_complete":False
})
print(json.dumps({"reading_objects":len(records),"primary_articles_reread":2,"unique_article_increment":0,"code_text_reread":7,"lab94":"not_created"},ensure_ascii=False))
