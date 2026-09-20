"""Independent recomputation of the saved report; does not import early_gpt."""
from __future__ import annotations
import argparse
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SAVED = HERE / "outputs/formal-20260920/report.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=SAVED)
    args = parser.parse_args()
    raw = args.report.read_bytes()
    data = json.loads(raw)
    for name,digest in data["input_sha256"].items():
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest() == digest, name
    counts = [116534784,124439808,354823168,774030080,1557611200]
    rows = [data["gpt2018_pretrained"],*data["gpt2_releases"]]
    for i,(row,expected) in enumerate(zip(rows,counts)):
        d,L,V,T = (row[name] for name in ["width","layers","vocabulary","context"])
        by_formula = V*d + T*d + L*(12*d*d+13*d) + (2*d if i else 0)
        assert by_formula == row["total"] == expected
        assert sum(row["components"].values()) == expected
    for row in data["gpt2_releases"]:
        assert row["weights_GiB_if_2_bytes_each_only"] == row["total"] / 2**29
        kv = row["layers"]*2*1024*row["heads"]*64*2
        assert kv/2**30 == row["full_MHA_KV_GiB_B1_S1024_2_bytes"]
    for row in data["gpt3_6NT"]:
        exact = Decimal(row["rounded_parameters_from_D1_millions"])*10**6*300*10**9*6
        assert str(int(exact)) == row["approximate_flops"]
        assert float(exact/Decimal(86400*10**15)) == row["PF_days"]
    obj = data["objective"]
    p = 1/(1+math.exp(-1))
    assert math.isclose(obj["classification_loss"], -math.log(p), abs_tol=1e-15)
    assert math.isclose(obj["combined_mean_loss"], -math.log(p)+.75*math.log(2),abs_tol=1e-15)
    expected_grad = [p-1,1-p]
    assert all(abs(a-b)<1e-15 for a,b in zip(expected_grad,obj["head_gradient_from_classification_only"]))
    new_gap = 1+.2*(1-p)
    assert math.isclose(obj["classification_loss_after_one_head_step"],math.log1p(math.exp(-new_gap)),abs_tol=1e-15)
    score = data["candidate_scoring"]
    assert (score["average_winner"],score["ratio_winner"]) == ("A","B")
    fixture = json.loads((HERE/"data/prompt-fixture.json").read_text(encoding="utf-8"))
    actual = [c for c in fixture["cases"] if c["K"] is not None]
    for case,budget in zip(actual,data["actual_GPT2_tokenizer_prompt_budget"]):
        assert budget["prompt_tokens"] == len(case["ids"])
        assert budget["remaining_tokens"] == 1024-128-len(case["ids"])
    assert data["cached_attention"]["q2_k4"] == [[1,1,1,0],[1,1,1,1]]
    assert [sum(row) for row in data["packed_documents"]["ordinary_causal"]] == [1,2,3,4,5,6]

    # Current Python version may differ; numerical content and input hashes must not.
    run = subprocess.run([sys.executable,"-X","utf8",str(HERE/"early_gpt.py")],capture_output=True,text=True,encoding="utf-8",check=True)
    fresh = json.loads(run.stdout)
    expected = dict(data)
    fresh.pop("python")
    expected.pop("python")
    assert fresh == expected
    refused = subprocess.run([sys.executable,"-X","utf8",str(HERE/"early_gpt.py"),"--output-dir",str(args.report.parent)],capture_output=True,text=True,encoding="utf-8")
    assert refused.returncode != 0 and "FileExistsError" in refused.stderr
    assert args.report.read_bytes() == raw
    print("PASS: independent parameter/FLOPs/loss/gradient/budget/mask recomputation; repeatable CLI and no overwrite.")
    print("Report SHA256:",hashlib.sha256(raw).hexdigest())
    print("Tokenizer IDs are saved actual measurements; use tokenizer_probe.py with verified local source to re-encode.")


if __name__ == "__main__":
    main()
