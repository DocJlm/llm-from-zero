"""Record the completed, file-specific reread without increasing unique counts."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
source_path = ROOT / "research/manifests/application-agent-control-sources.json"
sources = json.loads(source_path.read_bytes())


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


observations = [
    ("Full1311 lines, all inline code/output, all seven exercises and subquestions, reference entries.",
     ["777074", "5b84e8", "558c6d", "2031c6", "952827", "ce049c"],
     ["Concrete decomposition of client/parser/executor/history helps explain control flow.",
      "Final text, completed plan, and feedback acceptance are not independent task verification.",
      "Static-plan implementation differs from diagram4-2 replanning; role-prompt and reflection benefit claims require task-specific evidence.",
      "Seven exercise sets read; no model, shopping, travel, email, device, or calculator experiment executed."]),
    ("Full74 lines including entrypoint.", ["abcd80"],
     ["Streaming start prints success before completion; exception returnsNone and no typed finish/usage result.",
      "Client timeout is not a total controller wall-time budget."]),
    ("Full110 lines including search and tool registry entrypoint.", ["abcd80"],
     ["Errors and useful observations share a string return type.",
      "Top-three organic snippets omit original URLs; tool lookup alone does not implement argument schema/authorization/deduplication."]),
    ("Full99 lines including parser and entrypoint.", ["abcd80"],
     ["Max_steps counts outer think entries, not all network retries; final/error/budget reasons are conflated in prints.",
      "Thought is printed but omitted from history; Finish prefix and unanchored regex are not a strict action protocol.",
      "Full script's DOTALL input helper differs from the inline body's direct match/group fragment."]),
    ("Full125 lines including all prompts and entrypoint.", ["7b07c2"],
     ["literal_eval top-level list check lacks element/count bounds; effective outer calls are1+n for valid nonempty plan.",
      "Single static plan is never revised by run; failures can become empty step answers while printing completion.",
      "Full script initializes final_answer for empty plan, unlike inline Executor fragment; run prints rather than returns final answer."]),
    ("Full163 lines including all prompts, Memory and entrypoint.", ["7b07c2"],
     ["Maximum outer calls1+2m; stopping at reflection j takes2j and no further rewrite.",
      "Substring-based no-improvement stop can misread negation or quotation; saved execution content is generated text, not executed code.",
      "get_trajectory is not used in run; persisted in-object records are not proof that all past feedback reaches the model."]),
    ("All diagram nodes/arrows; original plus white-background viewing render.", ["view_image", "1b0640"],
     ["Thought self-loop and tool/environment exchanges are visible; stop, permissions and budget are absent from diagram."]),
    ("All diagram nodes/arrows; original plus white-background viewing render.", ["view_image", "1b0640"],
     ["Replan has More Tasks/Respond branches, broader than implemented static-plan loop."]),
    ("All diagram nodes/arrows; original plus white-background viewing render.", ["view_image", "1b0640"],
     ["External/internal evaluation feeds reflection and long-term Experience; this is not proof of actual code execution or persistence in Reflection.py."]),
    ("Entire three-row comparison table.", ["view_image"],
     ["Task-to-pattern recommendations are qualitative; high-reliability requirements do not establish reflection superiority."]),
]
assert len(observations) == len(sources["next_datawhale_reread_batch"]) == 10
entries = []
for spec, (scope, evidence, findings) in zip(sources["next_datawhale_reread_batch"], observations):
    actual = identity(ROOT / spec["path"])
    assert actual["sha256"] == spec["sha256"]
    entries.append({**actual, "repository": spec["repository"], "revision": spec["revision"],
                    "upstream_path": spec["upstream_path"],
                    "previous_reading_record": spec["previous_reading_record"],
                    "status": "full_selected_object_reread",
                    "scope": scope, "evidence": evidence, "observations": findings,
                    "increment_unique_read_count": False, "upstream_code_executed": False})
result = {
    "schema_version": "agent-control-datawhale-reread-v1", "date": "2026-10-06",
    "notes": identity(ROOT / "research/reading/application-agent-control-datawhale-notes.md"),
    "entries": entries,
    "viewing_derivatives": [identity(ROOT / f".references/application-agent-control-code/datawhale-white-render/4-{n}.png")
                            for n in [1, 2, 3]],
    "viewing_note": "White alpha compositing solely for legible inspection; original snapshot bytes verified unchanged.",
    "notebook_scope": "Selected chapter4 has five Python modules, no Notebook; no chapter1 or other Notebook claimed read here.",
    "independent_review": False, "model_execution": False,
}
path = ROOT / "research/reading/application-agent-control-datawhale-ledger.json"
with path.open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"reread_objects": len(entries), "new_unique_read_completions": 0,
                  "source_hashes_verified": len(entries), "model_execution": False}))
