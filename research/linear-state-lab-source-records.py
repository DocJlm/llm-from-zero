"""Hash only the precise sources actually reread for Lab50; never declares a PDF fully read."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"research/reading/linear-state-lab-source-records.jsonl"


def identity(relative):
    path=ROOT/relative
    return {"path":relative,"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}


records=[]
base={"reader":"/root/read_foundations","date":"2026-09-20"}
linear=".references/linear-state/linear-transformers-v3/"
kimi=".references/moonshot-primary/Kimi-Linear/8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3/"
for path,version,wanted in [
    (linear+"source.pdf","arXiv:2006.16236v3","2e655ef4a8d85428b576c8e0827d68f1c97950318ba03c9887c5b019a9a332fd"),
    (kimi+"tech_report.pdf","8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3","74f2523f14f52b8a0ba314f8ca3d96d14a1efff2b12aad191e43dd76cc23bf46")]:
    source=identity(path)
    assert source["sha256"]==wanted
    records.append(base|{"status":"identity_checked_only","version":version,"source":source,
                          "read_scope":"PDF hash only; per-page rereading is listed separately; not a new full-report reading claim."})
observations={
    3:"Eq3–6 moves the sum only after choosing a feature kernel; finite-dimensional exact softmax is not assumed.",
    4:"ELU+1, causal S/z, numerator gradients and the denominator chain rule; old softmax cost wording needs cached baseline context.",
    5:"Algorithm1 takes mapped Q/K and unnormalized numerator; forward S and reverse adjoint sums differ in direction.",
    11:"Full appendix A page: elementwise Q only changes its own numerator, K changes all later same-document outputs.",
    12:"Read remaining derivative text, Figure5 axes and quality/time tradeoff, then cached-softmax definition in C.1.",
    13:"Read both original tables; Table5(b) GPU batch1 cached70.4/linear61.3, not cross-device6.6; table4 is throughput."}
for page,observation in observations.items():
    records.append(base|{"status":"full_selected_page_text_and_image_reread","repository":"arXiv:2006.16236",
        "commit":"v3 (paper version, not Git)","page":page,"read_scope":"This physical page only; no whole-report rereading claim.",
        "knowledge_points":observation,"writing_observations":"Teach equations using an original three-record example and explicit shapes, not paper prose translation.",
        "technical_caveats":"Original runtime and quality conditions do not establish this lab's GPU performance.",
        "course_mapping":"course-linear-attention-state",
        "text":identity(linear+f"page-{page:03}.txt"),"image":identity(linear+f"page-{page:03}.png")})
for page,observation in {
    3:"Delta squared reconstruction gradient; scalar GDN; decay/write endpoint notation checked against appendix.",
    4:"KDA transition order, WY/UT lower-triangular mixing, beta placement; diagram dimensions inspected.",
    25:"Induction requires write i to propagate through i+1..r; at r=i the propagation is identity.",
    27:"Read entire pseudocode: q scaling, fp32, divisibility, log differences and inclusive output triangle despite strict comment."}.items():
    record=base|{"status":"full_selected_page_image_reread","repository":"MoonshotAI/Kimi-Linear",
        "commit":"8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3","page":page,
        "read_scope":"This physical page only; page3 read from image, other selected pages also from extracted text.",
        "knowledge_points":observation,"writing_observations":"Define interval and shapes directly; do not turn beginner chapter into errata catalogue.",
        "technical_caveats":"Core state only; no short convolution/output gate/full hybrid model claim.",
        "course_mapping":"course-linear-attention-state","image":identity(kimi+f"tech_report-pages/page-{page:03}.png")}
    if page!=3: record["text"]=identity(kimi+f"tech_report-pages/page-{page:03}.txt")
    records.append(record)
source=identity(".references/moonshot-primary/Kimi-Linear/fla-reference/f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641/fla/ops/kda/naive.py")
assert source["sha256"]=="07032850f9bf0b7275fb0bd550e12f18bcaeb50add46361156eb439434526d07"
records.append(base|{"status":"full_selected_source_file_read","repository":"fla-org/flash-linear-attention",
    "commit":"f0de028bf3a4a6bb7c39f9c9585c4f03a7b72641","source":source,
    "read_scope":"Entire naive.py, both functions; not production kernels or full repository; not executed.",
    "knowledge_points":"Decay before prediction error; default q scale; casts float32; chunk length divisibility; final state.",
    "writing_observations":"Lab uses separate original float64 implementation and adds its own doc/valid/resume contract.",
    "technical_caveats":"No claim that reference's protocol natively implements our arbitrary tails or document reset.",
    "course_mapping":"course-linear-attention-state"})
for name in ["linear-state-design.md","linear-state-primary.md","linear-state-source-records.jsonl",
             "linear-state-source-arithmetic.json","kimi-linear-primary.md","kimi-linear-handoff.md"]:
    records.append(base|{"status":"full_collaborative_note_read","source":identity("research/reading/"+name),
        "read_scope":"Whole indicated note/ledger, not original-report reading ownership.",
        "knowledge_points":"Approved scope, prior true reading and boundary conditions used to avoid duplicate/full-read claims."})
records.append(base|{"status":"full_collaborative_manifest_read","source":identity("research/manifests/kimi-linear-fla-reference.json"),
    "read_scope":"Source snapshot/commit identity manifest, not contents of all files in it."})
records.append(base|{"status":"partial_source_read","source":identity("research/reading/kimi-linear-evidence.py"),
    "read_scope":"Lines1–140 only in this batch; not marked whole-file reread.",
    "knowledge_points":"Prior recurrence/transition/UT helper design reused as mathematics; original Lab50 inputs differ."})
with DEST.open("x",encoding="utf-8") as file:
    for record in records: file.write(json.dumps(record,ensure_ascii=False)+"\n")
print(json.dumps({"records":len(records),"path":DEST.relative_to(ROOT).as_posix(),"new_whole_report_read_claims":0},ensure_ascii=False))
