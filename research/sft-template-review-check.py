"""Bounded independent review: chapter snippets and a tiny CE derivative, offline."""
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
import ast
import contextlib
import hashlib
import io
import json
import math
import re
import torch
import torch.nn.functional as F
import transformers
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
chapter = ROOT / "research/reading/sft-drafts/chat-templates-and-labels.md"
raw = chapter.read_text(encoding="utf-8")
codes = re.findall(r"```python\s*\n(.*?)```", raw, re.S)
assert len(codes) == 7
probe_path = ROOT / "research/reading/sft-template-primary-probe.json"
probe = json.loads(probe_path.read_text(encoding="utf-8"))
probe_script = ROOT / "research/sft-template-primary-probe.py"
manifest_path = ROOT / "research/manifests/sft-template-primary.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
assert hashlib.sha256(probe_script.read_bytes()).hexdigest() == probe["script_sha256"]
assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == probe["manifest_sha256"]
for source in manifest["sources"]:
    assert hashlib.sha256((ROOT / source["path"]).read_bytes()).hexdigest() == source["sha256"]
assert transformers.__version__ == "4.57.6"

outputs = []
def execute(index, namespace):
    tree = ast.parse(codes[index])
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            raise AssertionError("Unexpected import in chapter")
        if isinstance(node, ast.ImportFrom):
            assert node.module == "transformers" and [a.name for a in node.names] == ["AutoTokenizer"]
    capture = io.StringIO()
    with contextlib.redirect_stdout(capture):
        exec(compile(tree, f"sft-chapter-block-{index+1}", "exec"), namespace)
    outputs.append({"block": index + 1, "stdout": capture.getvalue()})

toy = {}
execute(0, toy)
assert toy["ids"] == probe["toy_tokens"]
execute(1, toy)
assert toy["labels"] == probe["labels_unshifted"]
execute(2, toy)
assert outputs[-1]["stdout"] == "4 4 -> 7\n5 7 -> 5\n10 4 -> 9\n11 9 -> 5\n"
assert toy["targets"] == probe["labels_unshifted"][1:]

# The two padding fragments require caller-supplied arrays, as their comments imply.
short_ids = [2, 3, 6, 5, 4, 7, 5, 5, 5]
correct = [-100] * 5 + [7, 5, -100, -100]
bad_env = {"input_ids": torch.tensor(short_ids), "labels": torch.tensor(correct), "pad_token_id": 5}
execute(3, bad_env)
assert bad_env["labels"].tolist() == [-100] * 5 + [7, -100, -100, -100]
good_env = {"input_ids": short_ids, "attention_mask": [1] * 7 + [0] * 2,
            "assistant_mask": [0] * 5 + [1, 1, 0, 0]}
execute(4, good_env)
assert good_env["labels"] == correct

# Execute the printed tokenizer example while substituting only the acquisition location.
# All protocol arguments/revision must still be exactly those stated in the chapter.
revision = "c1899de289a04d12100db370d81485cdf75e47ca"
local_qwen = ROOT / ".references/huggingface/Qwen/qwen3-initial/Qwen3-0.6B" / revision
original_loader = AutoTokenizer.from_pretrained
def offline_loader(identifier, **kwargs):
    assert identifier == "Qwen/Qwen3-0.6B"
    assert kwargs == {"revision": revision, "trust_remote_code": False}
    return original_loader(local_qwen, local_files_only=True, trust_remote_code=False)
real = {}
with patch.object(AutoTokenizer, "from_pretrained", side_effect=offline_loader):
    execute(5, real)
assert outputs[-1]["stdout"] == probe["qwen_rendered_training"] + "\n"
execute(6, real)
assert real["prompt"] == probe["qwen_non_thinking_generation_prefix"]

qwen, messages = real["tokenizer"], real["messages"]
exceptions = {}
for name, kwargs in (
    ("adding_mask_to_display_example", {"tokenize": False, "return_assistant_tokens_mask": True}),
    ("display_with_dict", {"tokenize": False, "return_dict": True, "return_assistant_tokens_mask": True}),
):
    try:
        qwen.apply_chat_template(messages, **kwargs)
    except ValueError as error:
        exceptions[name] = str(error)
    else:
        raise AssertionError("Missing expected API contract failure")
complete = qwen.apply_chat_template(messages, tokenize=True, return_dict=True, return_assistant_tokens_mask=True)
assert dict(complete) == probe["qwen_encoded"]
assert len(complete["assistant_masks"]) == len(complete["input_ids"]) == 26
assert sum(complete["assistant_masks"]) == 0

# Independently construct the 12 x 10 classification array; no language model.
targets = torch.tensor(toy["targets"], dtype=torch.long)
probabilities = torch.full((12, 10), .1, dtype=torch.float64)
for row, correct_p in zip((4, 5, 10, 11), (.8, .5, .25, .9)):
    probabilities[row] = (1 - correct_p) / 9
    probabilities[row, targets[row]] = correct_p
logits = probabilities.log().requires_grad_()
loss = F.cross_entropy(logits, targets, ignore_index=-100)
gradient, = torch.autograd.grad(loss, logits)
expected = torch.zeros_like(logits)
for row in (4, 5, 10, 11):
    expected[row] = probabilities[row] / 4
    expected[row, targets[row]] -= .25
assert torch.allclose(gradient, expected, atol=1e-15, rtol=0)
expected_loss = -sum(map(math.log, (.8, .5, .25, .9))) / 4
assert abs(float(loss.detach()) - expected_loss) < 1e-15
new_loss = -sum(map(math.log, (.8, .5, .25))) / 3
assert abs(expected_loss - .601986402162968) < 1e-14
assert abs(new_loss - .7675283643313485) < 1e-14
assert (2 * 1 + 8 * 3) / 10 == 2.6 and (1 + 3) / 2 == 2
assert [sum(x != -100 for x in toy["labels"][:length][1:]) for length in (5, 6, 7, 12, 13)] == [0, 1, 2, 3, 4]

result = {
    "status": "bounded_review_checks_passed",
    "chapter_sha256": hashlib.sha256(chapter.read_bytes()).hexdigest(),
    "root_probe_script_sha256": probe["script_sha256"],
    "root_probe_sha256": hashlib.sha256(probe_path.read_bytes()).hexdigest(),
    "root_manifest_sha256": probe["manifest_sha256"],
    "source_identity_count": len(manifest["sources"]),
    "python_blocks": outputs,
    "snippet_execution_limits": "Blocks 1-3 as printed; blocks 4-5 supplied small caller arrays; block 6 exact arguments but loader directed to existing fixed local snapshot; block 7 reused that tokenizer. No weight/network loading.",
    "qwen_mask_api_errors": exceptions,
    "qwen_complete_flags": {"tokens": 26, "assistant_mask_sum": 0, "matches_root_probe": True},
    "loss": float(loss.detach()), "loss_without_last_eot": new_loss,
    "logit_gradient_shape": list(gradient.shape),
    "gradient_max_error": float((gradient - expected).abs().max()),
    "ignored_logits_zero": bool(torch.count_nonzero(gradient[targets == -100]) == 0),
    "question1_ambiguity": {"only_first_content": 1, "retain_second_response": 3},
    "six_questions": "Calculations and stated conditional cases checked; question 1 needs explicit second-turn scope.",
    "limits": "Did not rerun root's writing-guide/template probe, audit entire transformers, load model weights, train, or modify chapter/Lab52. CE check concerns logit gradients, not a full network input-gradient claim."
}
output = ROOT / "research/reading/sft-template-review-checks.json"
if output.exists():
    raise FileExistsError(output)
output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: result[k] for k in ("status", "chapter_sha256", "qwen_mask_api_errors", "qwen_complete_flags", "loss", "loss_without_last_eot", "gradient_max_error")}, ensure_ascii=False))
