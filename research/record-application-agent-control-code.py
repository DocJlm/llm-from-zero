"""Freeze evidence of selected source reading; this never imports upstream code."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "research/manifests/application-agent-control-code-acquisition.json"
acquisition = json.loads(MANIFEST.read_bytes())
READ = {
    "ysymyth/ReAct": {
        "README.md": (["03f5a7"], "Full31 lines, links not followed as part of this read.",
                      ["GPT-3 prompting examples use a500-question subset; README results are not a fresh reproduction or identical to every paper setting."]),
        "LICENSE": (["03f5a7"], "Full21 lines.",
                    ["MIT with2023 Shunyu Yao copyright; raw upstream snapshots remain ignored."]),
        "hotpotqa.ipynb": (["03f5a7"], "All six cells, Markdown/code; zero saved outputs and null execution counts.",
                          ["Seven outer steps may make14 explicit llm calls due to format recovery; forced finish[] adds an environment call.",
                           "No requests import in the notebook global namespace for the timeout handler; no code executed here."]),
        "wikienv.py": (["8579fd"], "Full168 lines.",
                       ["Repeated Lookup advances a cursor; identical action does not necessarily mean no progress.",
                        "finish sets done irrespective of correctness; Search miss does not clear old page/lookup state.",
                        "HTTP request has no explicit timeout and disambiguation search can recurse."]),
        "wrappers.py": (["8579fd"], "Full240 lines, including all wrappers and metric helpers.",
                        ["Answer EM/reward is separate from environment done.",
                         "Logging action/observation and saving full prompt/Thought are separate channels."]),
        "prompts/prompts_naive.json": (["03f5a7", "8579fd"], "Only eight key names/lengths plus entire webthink_simple6 value5893 characters; seven other values unread.",
                                      ["Six demonstrations show entity search, disambiguation, lookup and finish; preserved source encoding artifacts.",
                                       "These are prompt examples, not newly observed model trajectories."]),
    },
    "noahshinn/reflexion": {
        "README.md": (["ed2b86"], "All113 lines text/link syntax; two linked figure pixels and external pages not read in this batch.",
                      ["Explicit paper/authors/arXiv identity matches original research; saved experiment logs were not opened or rerun."]),
        "LICENSE": (["ed2b86"], "Full21 lines.",
                    ["MIT with2023 Noah Shinn copyright; no license inferred for independent external dependencies."]),
        "hotpotqa_runs/agents.py": (["e7cdb9", "58934f"], "Full393 lines.",
                                   ["Run uses AND for continuation; six steps can invoke Thought and Action separately up to12 times per trial.",
                                    "Finished, halted and EM-correct are separate; next failed trial may first reflect.",
                                    "Malformed parse returnsNone at unpacking; reset and truncation have specific boundaries, not universal recovery guarantees."]),
        "hotpotqa_runs/environment.py": (["58934f"], "Full101 lines.",
                                        ["Separate QAEnv computes truncated before increment; its parser returns a pair even on failure.",
                                         "This environment is not the path used by the selected ReactQA Notebook."]),
        "hotpotqa_runs/llm.py": (["58934f"], "Full29 lines.",
                                ["Completion/chat dispatch follows model-name prefix; returns content without controller-level usage/finish accounting."]),
        "hotpotqa_runs/util.py": (["58934f"], "Full67 lines.",
                                 ["Correct/incorrect/halted collections are distinct; answer-key logging does not imply inserting the key into model prompts."]),
        "hotpotqa_runs/prompts.py": (["95cd95"], "Full142 lines.",
                                    ["Prompt allows as many steps as necessary while controller has explicit caps.",
                                     "Reflection diagnoses possible reasons using failed trajectory, not a verified causal explanation."]),
        "hotpotqa_runs/notebooks/ReactQA.ipynb": (["ed2b86"], "All15 cells and the one saved stdout strategy description.",
                                                ["n=5 finite trials rerun only incorrect agents, preserving previous successes.",
                                                 "No saved execution/output for the main trial cell; no reproduction claimed."]),
        "programming_runs/reflexion.py": (["95cd95"], "Full101 lines.",
                                          ["Outer sampling uses bounded AND; initial generation is outside cur_iter loop.",
                                           "Internal tests and final evaluation are different gates; initial internal-pass branch breaks outer loop even if final evaluation fails."]),
        "programming_runs/generators/py_generate.py": (["4e5f39", "2ad53b"], "Full382 lines, all prompt constants, examples and functions; generic helper internals unread.",
                                                      ["Reflection instruction requests a short diagnosis rather than code, unlike duplicated paper appendixC3 wording.",
                                                       "ADD example has contradictory expected outputs; a later example labels empty-array access as passing.",
                                                       "Auxiliary indentation helper contains exec; read as text only, not adopted or executed."]),
        "alfworld_runs/main.py": (["4e9482"], "Full119 lines.",
                                 ["Trial counter is finite; memory update runs after each trial including the final one if enabled."]),
        "alfworld_runs/alfworld_trial.py": (["4e9482"], "Full161 lines.",
                                           ["Current fixed implementation has49 steps and up to6 short-output retries per llm call; paper's30-action rule is not identical.",
                                            "Previously solved environments are skipped but counted; cumulative success differs from a fresh round.",
                                            "Function returns success on done; external environment semantics not independently checked."]),
        "alfworld_runs/env_history.py": (["bd86a0"], "Full52 lines.",
                                        ["Second consecutive equal action marks exhausted without checking observations; caller executes the action before checking.",
                                         "Memory is context text, not a weight update."]),
        "alfworld_runs/generate_reflections.py": (["bd86a0"], "Full47 lines; referenced external few-shot file unread.",
                                                 ["Only unsuccessful non-skipped environments get a new plan; last-three plans may be passed as context."]),
    },
}


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


entries = []
for repo in acquisition["repositories"]:
    assert set(READ[repo["repository"]]) == {f["upstream_path"] for f in repo["files"]}
    for spec in repo["files"]:
        path = ROOT / spec["path"]
        actual = identity(path)
        assert actual["sha256"] == spec["sha256"]
        evidence, scope, findings = READ[repo["repository"]][spec["upstream_path"]]
        partial = spec["upstream_path"] == "prompts/prompts_naive.json"
        entry = {**actual, "repository": repo["repository"], "revision": repo["revision"],
                 "upstream_path": spec["upstream_path"], "url": spec["url"],
                 "status": "selected_value_read" if partial else "full_file_text_read",
                 "scope": scope, "evidence": evidence, "observations": findings,
                 "upstream_execution": False}
        if partial:
            value = json.loads(path.read_bytes())["webthink_simple6"].encode("utf-8")
            entry["selected_value"] = {"json_path": "$.webthink_simple6", "characters": len(value.decode()),
                                       "utf8_bytes": len(value), "sha256_of_decoded_utf8": hashlib.sha256(value).hexdigest()}
        if path.suffix == ".ipynb":
            cells = json.loads(path.read_bytes())["cells"]
            entry["cell_count"] = len(cells)
            entry["saved_output_count"] = sum(len(c.get("outputs", [])) for c in cells)
        entries.append(entry)
result = {
    "schema_version": "agent-control-code-reading-v1", "date": "2026-10-06",
    "acquisition": identity(MANIFEST),
    "notes": identity(ROOT / "research/reading/application-agent-control-code-notes.md"),
    "entries": entries, "upstream_execution": False, "independent_review": False,
    "not_read": ["Remaining seven ReAct prompt JSON values; other ReAct notebooks/data",
                 "Reflexion README figure pixels, fewshots.py and external ALFWorld few-shot files",
                 "Imported dependency/network/executor/generic-generation implementations and complete saved experiment logs"],
    "conclusion": "Inspected Reflexion implementations use finite counter/AND conditions; printed paper Algorithm1 OR is not attributed to all implementations.",
}
path = ROOT / "research/reading/application-agent-control-code-ledger.json"
with path.open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"files_text_read": sum(e["status"] == "full_file_text_read" for e in entries),
                  "json_partially_read": sum(e["status"] == "selected_value_read" for e in entries),
                  "source_bindings_verified": len(entries), "upstream_execution": False}))
