"""Check the two fixed exports and the chapter's small arithmetic examples offline."""
import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MANIFESTS = ROOT / "research" / "manifests"


def checked(path, entry):
    data = path.read_bytes()
    if len(data) != entry["bytes"] or sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError(f"source changed: {path.name}")
    return data


def compare():
    new = json.loads((MANIFESTS / "kimi-k31-pro-20261210.json").read_bytes())
    old = json.loads((MANIFESTS / new["baseline_manifest"]).read_bytes())
    old_files = {row["path"]: row for row in old["files"]}
    snapshots = {}
    for row in new["files"]:
        name = row["file"]
        raw = checked(ROOT / new["cache"] / name, row)
        if name.endswith(".json"):
            previous = old_files[name]
            baseline = checked(ROOT / previous["cache"], previous)
            snapshots[name] = [json.loads(blob) for blob in (baseline, raw)]

    original, pro = [config["text_config"] for config in snapshots["config.json"]]
    original_attention = original["linear_attn_config"]
    pro_attention = pro["linear_attn_config"]
    indexed = pro["dsa_config"]
    sparse = indexed["dsa_layers"]
    recurrent = pro_attention["kda_layers"]
    assert "dsa_config" not in original
    assert sparse == original_attention["full_attn_layers"] == pro_attention["full_attn_layers"]
    assert recurrent == original_attention["kda_layers"]
    assert sorted(sparse + recurrent) == list(range(1, 1 + pro["num_hidden_layers"]))
    assert sparse == list(range(4, 93, 4)) + [93]
    assert len(recurrent) == 69
    assert snapshots["config.json"][0]["vision_config"] == snapshots["config.json"][1]["vision_config"]
    for name in ("generation_config.json", "preprocessor_config.json"):
        before, after = snapshots[name]
        assert before == after, name
    for key in ("max_position_embeddings", "num_experts_per_token", "num_experts"):
        assert original[key] == pro[key]
    assert (pro["num_experts_per_token"], pro["num_experts"]) == (16, 896)
    context = pro["max_position_embeddings"]
    budget = indexed["index_topk"]
    assert (context, budget) == (1048576, 2048)

    scores = [1, 2, 8, 3, 4, 7, 9, 0]
    ranking = sorted(range(1, len(scores) + 1), key=lambda pos: scores[pos-1], reverse=True)
    assert ranking[:3] == [7, 3, 6]
    marks = [94, 96]
    passes = Fraction(sum(mark >= 95 for mark in marks), len(marks))
    assert passes == Fraction(1, 2)
    return dict(baseline=old["revision"], pro=new["revision"], dsa_layers=sparse, kda_layers=len(recurrent),
                index_heads=indexed["index_num_heads"], index_head_dim=indexed["index_head_dim"],
                position_limit=context, index_budget=budget, candidate_fraction=str(Fraction(budget, context)),
                experts_selected=pro["num_experts_per_token"], routed_experts=pro["num_experts"],
                toy_scores=scores, top_two=ranking[:2], top_three=ranking[:3], task_percentages=marks,
                binary_pass_rate=str(passes), mean_percent=sum(marks)/len(marks))


if __name__ == "__main__":
    result = json.dumps(compare(), ensure_ascii=False, indent=2) + "\n"
    print(result, end="")
