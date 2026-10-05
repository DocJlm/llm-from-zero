"""Record only the source scopes actually read for 1509."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/".references/application-rag-sources"
def read(p):
    return json.loads((ROOT/p).read_text(encoding="utf-8"))
def identity(p):
    raw=(ROOT/p).read_bytes()
    return {"path":p,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def save(p,value):
    with (ROOT/p).open("x",encoding="utf-8",newline="\n") as f:
        json.dump(value,f,ensure_ascii=False,indent=2); f.write("\n")

acq=read(".references/application-rag-sources/acquisition-v1.json")
for source in acq["sources"]:
    assert source["status"]=="downloaded_not_read"
    assert identity(source["path"])=={k:source[k] for k in ("path","bytes","sha256")}
paper={**identity(".references/application-rag-sources/rag-2005.11401v4.pdf"),
 "url":"https://arxiv.org/abs/2005.11401v4","version":"v4, 2021-04-12; first submitted 2020-05-22",
 "status":"full_text_all_figures_tables_and_appendices_read","text_pages":list(range(1,20)),
 "image_pages":[2,3,6,7,8,17,19],"figures":[1,2,3,4],"tables":[1,2,3,4,5,6,7],
 "appendices":list("ABCDEFGHI"),
 "evidence":["e59a77","13ac55","1ef156","3d9240","view_image of seven listed pages"],
 "observations":["Sequence sums doc-conditioned sequence probabilities; Token mixes at each position over the same retrieved set.",
                 "Freeze document encoder/index, train query encoder and generator; prior DPR retrieval supervision remains relevant.",
                 "Correct answer generation is not proof of citation support; appendix H retrieval collapse is an explicit failure.",
                 "Text p6 Both good17 versus table4 11.7 retained as inconsistency; appendix G trained/total parameters and 728-dimensional statement not used for estimates."],
 "execution":"not_performed; no RAG weights or Wikipedia index downloaded"}
alce={**identity(".references/evaluation-claims/alce/2023.emnlp-main.398.pdf"),
 "url":"https://aclanthology.org/2023.emnlp-main.398/","version":"EMNLP2023 official",
 "status":"bounded_reread","current_text_pages":[5,6],"current_image_pages":[5,6],
 "earlier_full_read_record":"research/reading/evaluation-claims-primary.md",
 "evidence":["bab1eb PDF SHA check","d1abaa","view_image p5-6"],
 "observations":["Vanilla prompts numbered retrieved passages; summaries/snippets are lossy.",
                 "Post-citation support differs from provenance of generation-time inputs; InlineSearch is limited to initial top100."],
 "execution":"no code/model/evaluation execution"}
library={**identity(".references/application-rag-sources/modeling_rag-transformers-4.57.3.py"),
 "url":"https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/rag/modeling_rag.py",
 "version":"installed pinned transformers4.57.3; copied bytes",
 "status":"bounded_source_read","line_ranges":[[497,661],[1030,1087],[1205,1215],[1451,1550],[1628,1665]],
 "evidence":["7a35ce","17d881","0ef47e"],
 "observations":["doc_scores normalized over supplied n_docs; Sequence puts doc log-prior once before token sum then doc logsumexp.",
                 "Token sums across docs before target-token accumulation; shift/pad/smoothing are additional concrete details.",
                 "Generation precomputes retrieved contexts and encoder outputs; retrieval selection detached, selected scores remain differentiable."],
 "execution":"static only; no imports/forward/loss execution"}
assert library["line_ranges"][-1][1]==len((ROOT/library["path"]).read_text(encoding="utf-8").splitlines())
allin=read("research/manifests/datawhalechina--all-in-rag.json")
cook=read("research/manifests/datawhalechina--llm-cookbook.json")
specs=[
 ("docs/chapter1/03_get_start_rag.md","ed8714",
  ["Full article including code, saved example and three exercises.",
   "Joining page_content loses stable source identifiers; blank lines and prompt instructions do not enforce support.",
   "Prose/code loader, import and max_tokens differ; missing comma in article, old output identity not current run."]),
 ("docs/chapter8/04_generation_sys.md","ed8714",
  ["Full article including Mermaid source, snippets and examples.",
   "Flowchart detail route unchanged versus main snippet rewrites non-list; quality assertions not supported by this saved trace."]),
 ("code/C1/01_langchain_example.py","a8e8ca",
  ["Full code; query/context assembled without citation registry; service configuration not executed."]),
 ("code/C1/02_llamaIndex_example.py","a8e8ca",
  ["Full code; global Settings plus generated index/query engine hide runtime defaults; no compatibility assertion."]),
 ("code/C8/rag_modules/generation_integration.py","a8e8ca",
  ["Full code; _build_context uses character len, excludes separators from budget and breaks at first oversized document.",
   "Empty selected pieces can still return a nonempty delimiter; list branch formats metadata, other branches invoke a model."]),
 ("code/C8/main.py","7a35ce",
  ["Full code; parent expansion changes model-visible objects; preserve identities/budget after expansion.",
   "Streaming UI can iterate complete returned strings; visible incremental text alone does not prove token streaming."])]
teaching=[]
for path,ev,obs in specs:
    row=next(r for r in allin["files"] if r["path"]==path)
    actual=identity(".references/datawhalechina/all-in-rag/"+path)
    assert actual["bytes"]==row["bytes"] and actual["sha256"]==row["sha256"],path
    teaching.append({**actual,"repository":allin["repository"],"revision":allin["commit"],
     "upstream_path":path,"url":f'https://github.com/{allin["repository"]}/blob/{allin["commit"]}/{path}',
     "status":"full_text_reread","lines":len((ROOT/actual["path"]).read_text(encoding="utf-8").splitlines()),
     "evidence":[ev],"observations":obs,"earlier_read_record":row.get("reading_record"),
     "execution":"none; no API or imports"})
nbpath="content/必修四-LangChain Chat with Your Data/6.问答 Question Answering.ipynb"
nbrow=next(r for r in cook["files"] if r["path"]==nbpath)
nb=identity(".references/datawhalechina/llm-cookbook/"+nbpath)
assert nb["sha256"]==nbrow["sha256"] and nb["bytes"]==nbrow["bytes"]
cells=read(nb["path"])["cells"]
assert len(cells)==60 and sum(len(c.get("outputs",[])) for c in cells)==17
assert all(all(mime.startswith("text/") for mime in o.get("data",{})) for c in cells for o in c.get("outputs",[]))
mirrorpath="docs/C4/6. 问答 Question Answering.md"
mirror=identity(".references/datawhalechina/llm-cookbook/"+mirrorpath)
mirrorrow=next(r for r in cook["files"] if r["path"]==mirrorpath)
assert mirror["sha256"]==mirrorrow["sha256"]
teaching.append({**nb,"repository":cook["repository"],"revision":cook["commit"],"upstream_path":nbpath,
 "status":"full_notebook_text_code_and_saved_text_outputs_reread","cells":60,"saved_text_outputs":17,
 "evidence":["6fa611","bab1eb"],"earlier_read_record":nbrow["reading_record"],
 "observations":["Stuff/map-reduce/refine differ in information loss, order and budget; no universal quality guarantee.",
                 "Template overwrite changes language conditions; returned documents are not claim support mappings.",
                 "A correct ambiguous follow-up alone does not prove state persistence; raw saved output and narrative differ."],
 "duplicate_mapping":{"counterpart":mirror,"earlier_record":mirrorrow["reading_record"],
                      "mapping_evidence":"research/reading/systems-cookbook-c4-mirror-evidence.json",
                      "current_counterpart_read":"identity_only_not_full_reread","identical_bytes":False},
 "execution":"No notebook cell run; upstream outputs remain upstream historical data."})
records=[paper,alce,library,*teaching]
manifest={"date":"2026-10-06","status":"adopted_reading_recorded_design_pending",
 "acquisition":identity(".references/application-rag-sources/acquisition-v1.json"),
 "pdf_preparation":identity(".references/application-rag-sources/pdf-preparation-v1.json"),
 "records":records,"model_execution":False,"new_full_papers":1,"reread_tutorial_files":7,
 "notes":[identity("research/reading/application-rag-primary-notes.md"),identity("research/reading/application-rag-teaching-notes.md")]}
save("research/manifests/application-rag-sources.json",manifest)
save("research/reading/application-rag-source-ledger.json",{"date":"2026-10-06","records":records})
print(json.dumps({"records":len(records),"new_full_papers":1,"rag_pages":19,"tutorial_files_reread":7,
                  "notebook_cells":60,"scope":"Reading and identities only, no implementation or model execution."},ensure_ascii=False))
