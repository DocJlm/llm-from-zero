"""Render a specified fixed local Jinja file; no tokenizer, model, API or network."""
import argparse
import hashlib
import json
from pathlib import Path

import transformers
from transformers.utils.chat_template_utils import _compile_jinja_template

EXPECTED = "a4c9919cbbd4acdd51ccffe22da049264b1b73e59055fa58811a99efbd7c8146"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", type=Path, required=True)
    args = parser.parse_args()
    raw = args.template.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == EXPECTED
    template = _compile_jinja_template(raw.decode("utf-8"))
    question = {"role": "user", "content": "请解释token。"}
    tool = {"name": "lookup", "arguments": {"word": "token"}}
    pending = [question, {"role": "assistant", "thinking": "CURRENT_TOOL_THINK", "tool_calls": [tool]},
               {"role": "tool", "content": "词元"}]
    done = pending + [{"role": "assistant", "content": "答案", "thinking": "OLD_FINAL_THINK"}, question]
    cases = {
        "default": ([question], {}),
        "low": ([question], {"reasoning_effort": "low"}),
        "initial_system_as_developer": ([{"role": "system", "content": "CUSTOM_INSTRUCTION"}, question], {}),
        "pending_tool": (pending, {}),
        "completed_tool_history": (done, {}),
        "final_training": ([question, {"role": "assistant", "content": "答案", "thinking": "TRAIN_THINK"}],
                           {"add_generation_prompt": False}),
    }
    rendered = {}
    for name, (messages, overrides) in cases.items():
        kwargs = {"messages": messages, "tools": [], "builtin_tools": [], "add_generation_prompt": True,
                  "strftime_now": lambda fmt: "2026-09-19"}
        rendered[name] = template.render(**(kwargs | overrides))
    assert "Reasoning: medium" in rendered["default"]
    assert "Reasoning: low" in rendered["low"]
    assert "<|start|>developer<|message|># Instructions\n\nCUSTOM_INSTRUCTION" in rendered["initial_system_as_developer"]
    assert "CURRENT_TOOL_THINK" in rendered["pending_tool"]
    assert "CURRENT_TOOL_THINK" not in rendered["completed_tool_history"]
    assert "OLD_FINAL_THINK" not in rendered["completed_tool_history"]
    assert "<|call|>" in rendered["pending_tool"]
    assert rendered["final_training"].endswith("答案<|return|>")
    assert "TRAIN_THINK" in rendered["final_training"]
    print(json.dumps({"scope": "literal Jinja rendering only, no token-ID or model-generation check",
                      "template_sha256": EXPECTED, "transformers": transformers.__version__,
                      "cases": rendered}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
