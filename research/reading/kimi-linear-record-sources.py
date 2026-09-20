"""Transcribe already completed reading notes into a source ledger.

This does not download/read/summarize sources or infer completion from files.
The per-page observations were written after actual text and image reading.
"""

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
READING = ROOT / "research/reading"
MANIFESTS = ROOT / "research/manifests"
COMMIT = "8c1d85eb6b5f8fcefb15758691b0ce50b0827ce3"
BASE = ROOT / ".references/moonshot-primary/Kimi-Linear" / COMMIT
PDF_SHA = "74f2523f14f52b8a0ba314f8ca3d96d14a1efff2b12aad191e43dd76cc23bf46"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert digest(BASE / "tech_report.pdf") == PDF_SHA
    notes = (READING / "kimi-linear-primary.md").read_text(encoding="utf-8")
    pages = []
    records = []
    for line in notes.splitlines():
        match = re.fullmatch(r"\| (\d+) \| (.*?) \| (.*?) \|", line)
        if match is None:
            continue
        page, knowledge, caveat = int(match[1]), match[2], match[3]
        text = BASE / f"tech_report-pages/page-{page:03}.txt"
        image = BASE / f"tech_report-pages/page-{page:03}.png"
        pages.append({"physical_page": page,
                      "text_cache": text.relative_to(ROOT).as_posix(), "text_sha256": digest(text),
                      "image_cache": image.relative_to(ROOT).as_posix(), "image_sha256": digest(image)})
        records.append({
            "source": "Kimi Linear: An Expressive, Efficient Attention Architecture",
            "repository": "MoonshotAI/Kimi-Linear", "commit": COMMIT,
            "path": "tech_report.pdf", "source_sha256": PDF_SHA,
            "physical_page": page, "status": "full_page_read",
            "read_scope": "Complete page text and rendered page image; figures, tables or code present on that page included.",
            "knowledge_points": knowledge, "writing_observations_and_technical_caveats": caveat,
            "course_mapping": "modern linear/recurrent/hybrid attention; finite state; chunk methods; evaluation and resource evidence",
            "date": "2026-09-20", "evidence": "research/reading/kimi-linear-primary.md",
        })
    assert [row["physical_page"] for row in pages] == list(range(1, 29))
    records.insert(0, {
        "source": "Kimi Linear technical report", "repository": "MoonshotAI/Kimi-Linear", "commit": COMMIT,
        "path": "tech_report.pdf", "source_sha256": PDF_SHA, "status": "full_text_and_page_images_read",
        "read_scope": "All 28 physical pages: body 1-18, reference list 19-23, contributions 24, derivations 25-26, full pseudocode 27, results 28; all 28 images.",
        "knowledge_points": "Error-correcting fast state with channelwise decay; corrected endpoint UT derivation; 3:1 KDA/MLA; matched 1.4T vs release 5.7T evidence; cache and FLOP limits.",
        "writing_observations": "Use a small reconstruction problem before naming delta rule; distinguish fast-state update from training slow parameters.",
        "technical_caveats": "Two formula inconsistencies have independent arithmetic counterexamples. A read reference list does not mean 126 external papers read. GPU kernels and model evaluations not reproduced.",
        "course_mapping": "modern architecture; linear and hybrid attention; systems/resource accounting; reading ablations",
        "date": "2026-09-20", "evidence": "research/reading/kimi-linear-primary.md",
    })
    records.append({
        "source": "Kimi Linear repository README", "repository": "MoonshotAI/Kimi-Linear", "commit": COMMIT,
        "path": "README.md", "source_sha256": digest(BASE / "README.md"), "status": "full_text_read",
        "read_scope": "Whole README text, example commands/code and citations; remote images not separately fetched. Corresponding figures inspected in report. Commands not executed.",
        "knowledge_points": "48B/3B release distinction, base/instruct entry points, FLA and deployment references.",
        "writing_observations": "README is a release/navigation source; technical explanations and evidence use report and fixed core code.",
        "technical_caveats": "No weights, remote code, deployment or trust_remote_code executed; LICENSE not counted as read.",
        "course_mapping": "model version and availability table; implementation references", "date": "2026-09-20",
    })
    acquired = json.loads((MANIFESTS / "kimi-linear-fla-reference.json").read_text(encoding="utf-8"))
    details = {
        "fla/ops/kda/naive.py": (
            "Both recurrent and chunk functions, all imports/signatures/body; text only, not executed.",
            "State [B,H,K,V]; float32 internal reference; q scales by K^-0.5; decay precedes reconstruction correction; UT beta row/column factors; initial/final state; chunk divisibility.",
            "Show explicit shape and query scaling contract before comparing output; use this as a reference formula anchor.",
            "Four-dimensional library reference was not executed; own float64 one-head CPU evidence is separate. Chunk division condition differs from own partial-tail wrapper."),
        "fla/layers/kda.py": (
            "Whole module including constructor, complete forward/cache behavior and remaining methods; imported helpers not followed.",
            "QKV shortconv default 4/SiLU; QK L2; low-rank forget/output gates; per-head A_log and per-channel dt_bias; RMSNorm/sigmoid output; library GVA; conv and recurrent cache.",
            "Separate forget, update and output gates. Default constructor values and optional library features are not a model configuration.",
            "No released model config read; short-convolution/RMSNorm internals and called chunk/fused kernels unread; no inference or performance claim."),
        "fla/ops/kda/gate.py": (
            "Whole file: torch reference, Triton forward/backward, wrappers and autograd; text only.",
            "logalpha=-exp(A_log)*softplus(x+dt_bias); threshold 20 chooses softplus approximation, not decay clipping; log-decay has no finite lower bound in this source.",
            "Use one numeric input to distinguish softplus implementation threshold from bounded log-decay introduced in a later method.",
            "No GPU execution or comparison of Triton gradients; helper imports unread. Keep original Linear and later K3 separate."),
        "fla/ops/kda/__init__.py": (
            "Entire export file.",
            "Exports chunk_kda and fused_recurrent_kda.",
            "An export points to further sources; it is not proof that those bodies have been read.",
            "Exported kernel implementation files were not read in this bounded pack."),
    }
    for item in acquired["files"]:
        source_path = ROOT / item["cache"]
        assert digest(source_path) == item["sha256"]
        scope, knowledge, writing, caveat = details[item["path"]]
        records.append({
            "source": "FLA release-era KDA reference", "repository": acquired["repository"],
            "commit": acquired["commit"], "path": item["path"], "source_sha256": item["sha256"],
            "status": "full_text_read", "read_scope": scope, "knowledge_points": knowledge,
            "writing_observations": writing, "technical_caveats": caveat,
            "course_mapping": "KDA method-to-code; gates/state; independent CPU principle checks", "date": "2026-09-20",
        })
    ledger = READING / "kimi-linear-source-records.jsonl"
    ledger.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
    verification = {"report_commit": COMMIT, "report_sha256": PDF_SHA,
                    "scope": "Hashes of the already-read 28 page text/image pairs. Reading claims are separately recorded in the ledger.",
                    "physical_pages": pages, "reading_ledger": ledger.relative_to(ROOT).as_posix(),
                    "record_count": len(records), "count_note": "34 records = 1 report summary + 28 page records + README + 4 code files; not 34 independent papers.",
                    "original_acquisition_manifest": "research/manifests/kimi-primary-kimi-linear.json",
                    "original_manifest_not_modified_by_this_task": True,
                    "code_acquisition_manifest": "research/manifests/kimi-linear-fla-reference.json"}
    (MANIFESTS / "kimi-linear-reading-evidence.json").write_text(json.dumps(verification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"records": len(records), "pages": len(pages), "report_sha_verified": True}))


if __name__ == "__main__":
    main()
