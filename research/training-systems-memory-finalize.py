"""Hash and document source-reading scope only; never imports/executes Torch."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research/reading"
PREFIX = "training-systems-memory-"


def identity(relative):
    data = (ROOT / relative).read_bytes()
    return {"path": relative, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def write_new(name, obj):
    target = READING / (PREFIX + name)
    if target.exists():
        raise FileExistsError(target)
    target.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


sources = json.loads((READING / (PREFIX + "acquisition.json")).read_text(encoding="utf-8"))["sources"]
for name in ("acquisition-supplement.json", "hooks-source.json"):
    sources.append(json.loads((READING / (PREFIX + name)).read_text(encoding="utf-8")))

# These are actual reading scopes, not an automated claim that cached files were read.
scopes = {
    "docs/source/notes/autograd.rst": (
        [[1, 95], [166, 373], [752, 899]], "selected_sections",
        "Graph history and saved values; leaf/requires-grad and grad modes; in-place version checks; saved-tensor hooks. Object identity may differ while storage is shared. Other sections not read."),
    "docs/source/tensor_view.rst": (
        [[1, 100]], "full_source_text",
        "Views share storage; slicing versus advanced indexing; reshape/flatten may copy; contiguous may return self. Linked APIs, NumPy and external blog not recursively read."),
    "docs/source/notes/cuda.rst": (
        [[234, 370], [420, 610]], "selected_sections",
        "Async/default and other streams; memory management and allocator options. 579–610 is only a partial custom-allocator example, not adopted or claimed as a full implementation review. Rest of page not read."),
    "docs/source/torch_cuda_memory.md": (
        [[1, 97]], "full_text_excluding_two_images",
        "Snapshot workflow, allocator-only visibility, allocation occurrence identifiers. Two embedded PNG screenshots at45–46 and57–58 not viewed; no visualizer or CUDA execution."),
    "torch/optim/adamw.py": (
        [[1, 181]], "full_source",
        "AdamW class/functional entry delegate to Adam with decoupled_weight_decay. Full file read, no execution or cited paper reading added."),
    "torch/optim/adam.py": (
        [[1, 271], [345, 539], [882, 969]], "selected_functions",
        "Constructor/state restore/init group/step, complete single-tensor branch and functional dispatch. Missing grads skip per-parameter lazy state; zeros_like moments; foreach/fused kernels not fully read."),
    "torch/optim/optimizer.py": (
        [[60, 88], [211, 217], [240, 275], [372, 406], [997, 1050]], "selected_functions_and_docs",
        "Grad-mode wrapper, scalar dtype, common foreach/fused docs, base constructor and zero_grad. Defaultdict reads can insert entries; zero_grad(False) only clears extant gradients. Whole Optimizer not audited."),
    "torch/autograd/graph.py": (
        [[238, 319]], "selected_complete_class",
        "saved_tensors_hooks context manager including warnings and enter/exit. Return detached wrapper; no original input reference cycle; unpack content/shape/dtype/device contract. save_on_cpu not read in full."),
    "torch/autograd/__init__.py": (
        [[243, 363]], "selected_complete_function",
        "backward accumulation, create_graph/retain_graph defaults and cycles. C++ engine and other Python functions not read."),
    "torch/cuda/memory.py": (
        [[212, 377], [525, 628], [822, 839], [864, 1056]], "selected_complete_functions",
        "empty_cache/stats/reset; allocated/reserved and peaks/public snapshot; mem_get_info; current history, snapshot schema and dump. Legacy history, summary, custom allocator and pool implementation not fully read."),
}

source_records = []
for item in sources:
    got = identity(item["path"])
    if got["sha256"] != item["sha256"] or got["bytes"] != item["bytes"]:
        raise ValueError("Acquired source changed: " + item["path"])
    text = (ROOT / item["path"]).read_text(encoding="utf-8")
    nlines = len(text.splitlines())
    record = {**got, "url": item["url"], "lines": nlines}
    marker = ".references/training-systems-memory/source/"
    if item["path"].startswith(marker):
        relative = item["path"][len(marker):]
        intervals, status, observation = scopes[relative]
        for start, end in intervals:
            if not 1 <= start <= end <= nlines:
                raise ValueError("Invalid range: " + relative)
        record.update(reading_status=status, ranges_1_based_inclusive=intervals,
                      observation=observation,
                      selected_lines=sum(b-a+1 for a,b in intervals))
    elif item["path"].endswith("release-v2.8.0.html") or item["path"].endswith("commit.html"):
        record.update(reading_status="release_tag_and_commit_identity_only",
                      observation="Read official release tag link/full commit identity, not full release notes/commit discussion.")
    else:
        record.update(reading_status="versioned_render_or_source_link_crosscheck_only",
                      observation="Cached official 2.8 HTML; selected web views only. Full HTML was not read and is not added to source-reading line count; substantive scopes refer to fixed source files above.")
    source_records.append(record)

inherited = [
    ("research/reading/training-upgrade-sources.md", "full", "Prior AMP/CUDA partial scope and Lab32 CPU observations inherited; no repeat run."),
    ("research/reading/torch-foundations-notes.md", "full", "Earlier Tensor/view/detach/leaf-grad notes and Lab12 scope; not new primary full reads."),
    ("research/reading/torch-optimization-notes.md", "full", "Earlier Adam/AdamW and None-versus-zero Lab15; no paper or experiment re-read claimed."),
    ("research/reading/torch-modules-notes.md", "lines40–62 fully visible; earlier broader output truncated", "Only relevant previous source table/Linear scope inherited; not a new full-file read."),
    ("research/reading/torch-checkpoints-notes.md", "lines1–28 fully visible; earlier broader output truncated", "Prior checkpoint and grad-mode scope inherited; no serialization-source full re-read."),
    ("research/reading/training-systems-execution-design.md", "full design as read before finalization", "Root draft only; no numerical execution or independent decoder audit. Review covers hooks/counters definitions; design may evolve after handoff."),
]
dependency_records = [{**identity(p), "reading_scope": scope, "observation": observation}
                      for p, scope, observation in inherited]
ledger = {
    "date": "2026-09-20", "kind": "bounded_primary_source_reading",
    "tag": "v2.8.0", "commit": "ba56102387ef21a3b04b357e5b183d48f0afefc7",
    "scope_warning": "Downloaded is not read. Full source text is not equivalent to viewing embedded screenshots or recursive links. Original acquisition statuses remain unchanged.",
    "activity": {"torch_imports": 0, "forwards": 0, "backwards": 0, "optimizer_steps": 0,
                 "cuda_calls": 0, "benchmarks": 0, "installs": 0},
    "sources": source_records, "inherited_and_design_dependencies": dependency_records,
    "unread_boundaries": [
        "Two memory-viz screenshots; no image pixel inspection.",
        "Most autograd/CUDA notes outside explicit intervals; C++ engine/allocator implementations.",
        "Adam foreach/fused kernels, legacy history and custom allocator implementations.",
        "Other PyTorch versions, all linked API pages, papers, and third-party tutorials.",
        "Root decoder full source not independently re-read in this bounded task.",
    ],
}
write_new("reading-ledger.json", ledger)

artifacts = sorted(p.relative_to(ROOT).as_posix() for p in READING.glob(PREFIX + "*")
                   if p.is_file() and not p.name.endswith("freeze.json"))
artifacts += ["research/training-systems-memory-acquire.py", "research/training-systems-memory-finalize.py"]
freeze = {
    "date": "2026-09-20", "kind": "source_reading_handoff_identity",
    "artifacts": [identity(p) for p in sorted(artifacts)],
    "sources": [identity(item["path"]) for item in sources],
    "checks": {"source_identity_checks_passed": len(source_records),
               "source_files_with_explicit_read_ranges": len(scopes),
               "all_ranges_within_source": True,
               "runtime_or_torch_validation": False},
    "notes": "No self hash. Dependency hashes in ledger identify the read versions; mutable root design is not an author-owned frozen file. No model/experiment output was produced.",
}
write_new("freeze.json", freeze)
print(json.dumps({"sources_verified": len(source_records), "artifacts": len(artifacts),
                  "freeze": identity("research/reading/" + PREFIX + "freeze.json")}, ensure_ascii=False))
