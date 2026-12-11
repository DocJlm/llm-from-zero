"""Find the actual materials for labs without handwritten details and repeat two assignments."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import ast
import json
import re
import subprocess
import sys
from part17_reader_zip import HERE, ROOT, digest, read, write


# In the order in which distinct linked packages occur on each lab page.
# A suffix must identify a single member, including any distinguishing subdirectory.
FILES = {
    "practice-audit": ["audit.py practice_io.py practice_tools.py configs/default.json data/practice.jsonl data/invalid-type.jsonl"],
    "video-generation": ["A_SPEC_V1.md a_mechanisms.py b_replay_motion.py"],
    "unified-multimodal": ["b-plan-v1/plan.json check_outputs.py", "fixtures.json verify_saved.py", "fixtures-primary.json verify_saved.py"],
    "multimodal-evidence-assistant": ["INSTALL.md constraints.txt", "version_walkthrough_v2.py page-summary.png page-correction.png", "check_transcript.py B5-response.json B6-response.json"],
    "research-question": ["author-cases-v1.json study-question-v1.json summarize_v1.py summary/report.json", "compare_weights.py"],
    "evidence-reading": ["my-reading-template.md reading-task-v1.json reference-judgments-v1.json check_arithmetic_v1.py"],
    "replication-target": ["difference-record-template.md protocol-v1.json replicate_v1.py", "inspect_rows.py probe-null-direction.json"],
    "controlled-comparisons": ["author-table-v1.json study-design-v1.json compare_v1.py", "missing_cell.py"],
    "failure-evidence": ["failure-notebook-template.md boundary-scenarios-v2.json interpret_v2.py", "execution/report.json"],
    "research-records": ["research-record-template.md packet/manifest.json reference-v2/report.json", "exercise_packets.py"],
    "small-lm-project": ["PROJECT-REPORT-v1.md audit_generation_v1.py", "CPU-PAIR.md"],
    "capability-project": ["122-capability-project/PROJECT-REPORT-v1.md 122-capability-project/cpu-contract-v1.json", "pair_answers.py"],
    "assistant-research": ["123-assistant-research/RESEARCH-REPORT-V1.md 123-assistant-research/execution-protocol-v1.json", "track_paragraphs.py paragraphs.json"],
    "research-reporting": ["124-research-reporting/REPORT-EXAMPLE-V1.md 124-research-reporting/claims-v1.json", "compare_claims.py"],
    "tinystories-audit": ["RESEARCH-DESIGN-V1.md examples-v1.json cpu-v1/report.json"],
    "glm-blank-infilling": ["RESEARCH-DESIGN-V1.md 126-glm-blank-infilling/inspect_layout.py cpu-v2/report.json"],
    "glm130b-gradient-shrink": ["RESEARCH-DESIGN-V1.md 127-glm130b-gradient-shrink/inspect_gradient.py cpu-v2/report.json"],
    "chatglm-context-budget": ["RESEARCH-DESIGN-V1.md 128-chatglm-context-budget/inspect_cache.py cpu-v2/report.json"],
    "glmv-curriculum-sampling": ["RESEARCH-DESIGN-V1.md run.py results/reference-v1.json"],
    "glm5-async-credit": ["training-design.md run.py cpu-run-v2/results.json"],
    "bebop-rejection": ["training-design.md run.py cpu-run-v1/results.json"],
    "sao-credit": ["training-design.md run.py cpu-run-v1/results.json"],
    "mhc-mixing": ["training-design.md run.py cpu-run-v1/results.json"],
}


def inventory():
    pages = read(HERE/"rank-shares-entries.json")["without_panels"]["lab"]
    assert set(pages) == {"labs/"+k for k in FILES}
    evidence = read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    table = {e["path"]: e for e in evidence["files"]}
    results = {}
    for page in pages:
        slug = page.split("/")[1]
        source = ROOT/"docs/zh-cn"/(page+".md")
        hrefs = re.findall(r'\[[^\]\n]*\]\(/([^)]*?\.zip)\)', source.read_text("utf-8-sig"))
        urls = list(dict.fromkeys(hrefs))
        assert set(urls) == {url for url, e in table.items() if "zh-cn/"+page+".html" in e["from_pages"]}, slug
        found = {}
        for url, group in zip(urls, FILES[slug], strict=True):
            archive = ROOT/"docs/public"/url
            identity = digest(archive)
            assert table[url]["sha256"] == identity
            selected = {}
            with ZipFile(archive) as z:
                for suffix in group.split():
                    matches = [m for m in z.namelist() if m == suffix or m.endswith("/"+suffix)]
                    assert len(matches) == 1, (slug, suffix, matches)
                    name, = matches
                    raw = z.read(name)
                    assert raw
                    if name.endswith(".json"):
                        json.loads(raw)
                    elif name.endswith(".jsonl"):
                        for line in raw.splitlines():
                            json.loads(line)
                    elif name.endswith(".py"):
                        ast.parse(raw, filename=name)
                    elif name.endswith((".txt", ".md")):
                        assert raw.decode("utf-8-sig").strip()
                    elif name.endswith(".png"):
                        assert raw.startswith(b"\x89PNG\r\n\x1a\n")
                    selected[name] = sha256(raw).hexdigest()
            found[url] = dict(sha256=identity, members=selected)
        results[slug] = dict(page_sha256=digest(source), links=len(hrefs), packages=found)
    return results


def inputs(results, slug, directory):
    url, data = next(iter(results[slug]["packages"].items()))
    with ZipFile(ROOT/"docs/public"/url) as z:
        for name, expected in data["members"].items():
            if "/results/" in name:
                continue
            member = Path(name)
            relative = Path(*member.parts[member.parts.index("labs"):])
            dest = (directory/relative).resolve()
            assert directory in dest.parents
            assert digest(ROOT/relative) == expected
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(z.read(name))
            assert digest(dest) == expected
    return directory/("labs/115-research-question" if slug == "research-question" else "labs/04-practice-audit")


def call(cwd, program, *args, status=0):
    command = [sys.executable, "-B", "-S", "-X", "utf8", str(program), *map(str, args)]
    p = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert p.returncode == status, p.stderr.decode("utf8", errors="replace")
    return json.loads(p.stdout) if not status else p.stderr.decode("utf8").strip()


def replay(results, cwd):
    folder = inputs(results, "practice-audit", cwd)
    program = folder/"audit.py"
    a = call(cwd, program, "--output", "all.json")
    b = call(cwd, program, "--learner", "小林", "--output", "one.json")
    c = call(cwd, program, "--learner", "小林", "--input", folder/"data/invalid-type.jsonl",
             "--output", "bad.json", status=1)
    assert a == read(cwd/"all.json") and b == read(cwd/"one.json")
    assert a["input_record_count"] == b["input_record_count"] == 4
    assert a["target_rate"] == b["target_rate"] == .8
    assert a["summary"] == dict(record_count=4, total_correct=28, total_questions=40, met_count=2, accuracy=.7)
    assert b["summary"] == dict(record_count=2, total_correct=18, total_questions=20, met_count=2, accuracy=.9)
    assert "第 2 行" in c and not (cwd/"bad.json").exists()
    folder = inputs(results, "research-question", cwd)
    program = folder/"summarize_v1.py"
    original = folder/"author-cases-v1.json"
    raw = original.read_bytes()
    assert raw.count(b'"timeout"') == 1
    variant = cwd/"my-cases.json"
    variant.write_bytes(raw.replace(b'"timeout"', b'"not_run"'))
    data = read(original)
    q6, = [q for q in data["cases"] if q["question_id"] == "Q6"]
    assert q6["B"] == {"state":"timeout", "success":None}
    q6["B"]["state"] = "not_run"
    assert data == read(variant)
    rows = []
    for source, out in [(original, cwd/"baseline"), (variant, cwd/"unresolved")]:
        row = call(cwd, program, "--input", source, "--output", out)
        assert row == read(out/"report.json")
        assert digest(out/"input.json") == digest(source) == row["input_sha256"]
        assert digest(out/program.name) == digest(program)
        rows.append(row)
    x,y = rows
    assert (x["question_weighted_difference"], x["equal_parent_difference"]) == ("3/8","1/3")
    assert (x["conditions"]["B"]["task_success"],x["conditions"]["B"]["success_given_complete"]) == ("3/4","6/7")
    assert y["conditions"]["B"]["task_success_bounds"] == ["3/4","7/8"]
    assert y["difference_bounds"] == ["3/8","1/2"]
    assert all(y[key] is None for key in ("question_weighted_difference","equal_parent_difference"))
    return dict(practice=[a, b, c], questions=rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    materials = inventory()
    with TemporaryDirectory() as tmp:
        runs = replay(materials, Path(tmp).resolve())
    packages = [p for row in materials.values() for p in row["packages"].values()]
    counts = dict(pages=len(materials), links=sum(r["links"] for r in materials.values()),
                  archives=len({p["sha256"] for p in packages}), selected=sum(len(p["members"]) for p in packages))
    report = dict(checker=digest(Path(__file__)), python=sys.version.split()[0], counts=counts,
                  materials=materials, runs=runs, scope="Selected members only. Executed only practice-audit and research-question counting tasks.")
    write(Path(__file__).with_suffix(".json"), report)
    print(counts)
