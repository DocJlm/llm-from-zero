"""Static preparation only: parse local source and create non-circular provenance."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/60-policy-divergence"


def item(relative):
    b=(ROOT/relative).read_bytes()
    return {"path":relative,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def main():
    parsed=[]
    for name in ["mechanisms.py","oracle.py","checks.py","run_lab.py","verify_saved.py"]:
        ast.parse((LAB/name).read_text(encoding="utf-8"),filename=name)
        parsed.append(name)
    source={"schema":"lab60-sources-v1","description":"Original teaching code; no upstream implementation copied or executed.",
            "design":item("research/reading/kl-course-design-freeze.json"),
            "fixture":item("research/reading/kl-course-lab60-fixture.json"),
            "approval":item("research/reading/kl-course-approval.md"),
            "reading_scope":item("research/reading/kl-course-reading-scope.md"),
            "evidence":[item(p) for p in ["research/reading/trust-region-primary-kl-notes.md",
                        "research/reading/trust-region-primary-trpo-notes.md",
                        ".references/trust-region-primary/blog/body-extracted-v2.txt",
                        ".references/trust-region-primary/trpo-v5/page-003.txt"]],
            "runtime_identity_policy":"Runtime identity hashes all generation/verification Python, fixture, requirements, and this manifest. This manifest does not hash itself."}
    with (LAB/"sources.json").open("x",encoding="utf-8",newline="\n") as handle:
        handle.write(json.dumps(source,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"syntax_files":parsed,"numerical_runs":0,"manifest":item("labs/60-policy-divergence/sources.json")}))


if __name__=="__main__":
    main()
