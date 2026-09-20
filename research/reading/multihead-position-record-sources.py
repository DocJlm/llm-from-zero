"""Write individually scoped notes from completed bounded primary reading."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
records = []

def add(label, scope, points, caveat, status="partial"):
    source = json.loads((root / "research/manifests" / f"multihead-position-{label}.json").read_text(encoding="utf-8"))
    records.append({"source": label, "url": source["url"], "sha256": source["sha256"],
                    "commit": source.get("commit"), "status": status, "read_scope": scope,
                    "knowledge_points": points, "technical_caveats": caveat,
                    "course_mapping": ["course-multi-head-attention", "course-positional-information"]})

add("attention-v7", "Physical p3 complete text+image, part of15-page paper", "Fig1encoder-decoder, postnorm,6layers,C512,shift+mask.", "Not decoder-only; partial source scope.")
add("attention-v7", "Physical p4 complete text+image", "Fig2per-head projections/concat/linear; Eq1andvariance footnote4.", "Independent zero-mean variance1 assumption is explicit in v7; absent in v1 footnote.")
add("attention-v7", "Physical p5 complete text+image", "Concat(heads)W_O plus dimensions; h8dk=dv64; FFN2048.", "Resolves missing v1 output projection equation; do not equate original postnorm/ReLU with nanoGPT.")
add("attention-v7", "Physical p6 complete text+image", "Sin/cos positions, fixed shift linear relation; learned alternative nearly equivalent; table1.", "May extrapolate is hypothesis, not guaranteed evaluation result. Last finite-width frequency is not exactly1/10000.")
add("attention-v7", "Physical p8 complete text+image", "Checkpoint averaging in test results, developmental ablation conditions begins.", "Table2En-Fr41.8 while same-page paragraph41.0; not used in chapters.")
add("attention-v7", "Physical p9 complete text+image", "Table3baseFFN2048 consistent; heads1/4/8/16/32BLEU24.9/25.5/25.8/25.8/25.4; learnedPE25.7vs25.8.", "En-De newstest2013/no checkpoint averaging; not long-context proof.")
add("roformer-v1", "Physical p1 complete text+image, part of12-page paper", "Abstract/intro contrast additive absolute with relative position via rotations.", "No arbitrary-length quality or per-pair monotonic decay claim adopted.")
add("roformer-v1", "Physical p2 complete text+image", "QKV position maps; learned/fixed absolute addition background.", "Early draft has Section x and inconsistent position symbol; Vaswani v7 used for sinusoidal formula.")
add("roformer-v1", "Physical p3 complete text+image", "Relative distance variants; content/position four-term decomposition; bias introduction.", "??andxxx placeholders; cited works not counted as read; lab bias is independently authored.")
add("roformer-v1", "Physical p4 complete text+image", "Section3.1relative position desideratum;3.2complete2D/block rotation; Eq11–16.", "Eq16RHS missing/miswritten transpose/index; use rotation principle only, not erroneous exact RHS.")
add("roformer-v1", "Physical p5 complete text+image", "Fig1rotatedQ/Kfeaturepairs; Section3.3startsdecay/linearattention.", "Section continues beyond read range; appendixA–C and evaluation unreviewed; paper remains partial.")
add("nanogpt-model", "Fixed cached model.py lines29–204;29–90repeat verification,91–204new scoped read", "FusedQKVreshape/transpose/concat/c_proj; MLP4C/GELU;pre-norm;wpe table;forwardpositionsandcropping.", "No upstream execution; lines205–end not claimed. API variableflash does not prove selected backend.")
(root / "research/reading/multihead-position-source-records.jsonl").write_text(
    "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8")
print(f"Wrote {len(records)} real scoped source records; all three full sources remain partial.")
