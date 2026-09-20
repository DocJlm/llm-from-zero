"""核对阅读记录与缓存文件身份；不把文件校验当作内容阅读证明。"""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
PDF_SHA = "f75208766c58a7eec434be61c93b5f7d904f2d2de31c02fca98dc9db0980fcae"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    from pypdf import PdfReader

    base = ROOT / ".references/olmo-family/olmo-3-v2"
    pdf = base / "source.pdf"
    assert sha(pdf) == PDF_SHA
    assert len(PdfReader(pdf).pages) == 118
    rows = [json.loads(line) for line in
            (ROOT / "research/reading/olmo3-report-reading.jsonl")
            .read_text(encoding="utf8").splitlines()]
    assert [row["physical_page"] for row in rows] == list(range(1, 119))
    required = {"repository", "commit", "path", "status", "read_scope",
                "knowledge_points", "writing_observations", "technical_caveats",
                "course_mapping", "date", "text_sha256", "render_sha256"}
    for row in rows:
        assert required <= row.keys()
        assert row["status"] == "full_text_read"
        assert sha(ROOT / row["path"]) == row["text_sha256"]
        assert sha(ROOT / row["render_path"]) == row["render_sha256"]
        for field in ("knowledge_points", "writing_observations", "technical_caveats"):
            assert isinstance(row[field], list) and all(row[field])
        extra = row.get("additional_render")
        if extra:
            assert sha(ROOT / extra["path"]) == extra["sha256"]
    manifest = json.loads((ROOT / "research/reading/olmo3-report-render-manifest.json")
                          .read_text(encoding="utf8"))
    renders = manifest["files"] + manifest["additional_renders"]
    assert len(renders) == 120
    assert len({entry["path"] for entry in renders}) == 120
    for entry in renders:
        path = ROOT / entry["path"]
        assert sha(path) == entry["sha256"]
        assert path.stat().st_size == entry["bytes"]
    assert {p.relative_to(ROOT).as_posix() for p in base.glob("render-*.png")} == {
        entry["path"] for entry in renders}
    return {
        "date": "2026-09-20",
        "pdf_sha256": PDF_SHA,
        "pdf_pages": 118,
        "page_records": 118,
        "text_hashes_verified": 118,
        "full_page_render_hashes_verified": 118,
        "detail_render_hashes_verified": 2,
        "duplicate_or_missing_page_records": 0,
        "manual_reading_attestation": {
            "pages": "1–118, including references and appendices",
            "figures": "1–43, every visible panel/diagram/prompt",
            "tables": "1–55, all displayed rows and columns",
            "note": "Reader attestation from actual text/image review, not proved by this script. "
                    "Figures42/43 themselves omit prompt text; omitted text was not read."
        },
        "not_read_this_task": ["linked source code", "model cards", "cited papers",
                               "external full prompts", "dataset files", "raw training logs"],
        "no_weights_or_training_or_api_calls": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = verify()
    body = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf8") as handle:
            handle.write(body)
    print(body, end="")
