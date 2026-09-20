"""Independent arithmetic replay, plus actual execution of seven draft code blocks.

Does not import the lab program for replay. Does not fetch sources or weights.
"""
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/26-gpt-oss"
SAVED = ROOT / "research/reading/gpt-oss-lab-run-20260919/report.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def close(actual, expected):
    assert math.isclose(actual, expected, rel_tol=1e-13, abs_tol=1e-15), (actual, expected)


def verify_models(report):
    facts = json.loads((LAB / "model-facts.json").read_text(encoding="utf-8"))
    primary = json.loads((ROOT / "research/manifests/gpt-oss-config-sources.json").read_text(encoding="utf-8"))
    meta = json.loads((ROOT / "research/reading/gpt-oss-arithmetic-report.json").read_text(encoding="utf-8"))
    mapping = {"layers":"num_hidden_layers", "experts":"num_experts", "selected":"experts_per_token",
               "width":"hidden_size", "expert_width":"intermediate_size", "vocab_rows":"vocab_size",
               "query_heads":"num_attention_heads", "kv_heads":"num_key_value_heads",
               "head_width":"head_dim", "window":"sliding_window"}
    for row, fact, prior in zip(report["models"], facts["models"], meta["models"], strict=True):
        assert row["source"] == fact["source"] and row["config"] == fact["config"]
        source = next(x for x in primary["sources"] if x["repository"] == row["source"]["repository"]
                      and x["path"] == "original/config.json")
        for key in ("repository", "path", "commit", "url", "sha256"):
            assert row["source"][key] == source[key]
        c = row["config"]
        assert c == {new:source["parsed_configuration"][old] for new,old in mapping.items()}
        d,I,E,k,L,V = (c[key] for key in ("width","expert_width","experts","selected","layers","vocab_rows"))
        qw,kw = c["query_heads"]*c["head_width"], c["kv_heads"]*c["head_width"]
        # Enumerate affine weights/biases rather than invoking the lab's grouped formula.
        attention = sum((out*d+out) for out in (qw,kw,kw)) + d*qw+d + c["query_heads"]+d
        expert_shapes = [(2*I,d),(d,I)]
        expert_weights = sum(a*b for a,b in expert_shapes)
        expert_biases = sum(a for a,b in expert_shapes)
        router_norm = E*d+E+d
        total = V*d + V*d + d
        active = V*d+d
        quantized, blocks = 0,0
        for _ in range(L):
            total += attention+router_norm+sum(expert_weights+expert_biases for _ in range(E))
            active += attention+router_norm+sum(expert_weights+expert_biases for _ in range(k))
            for _ in range(E):
                for rows,columns in expert_shapes:
                    quantized += rows*columns
                    blocks += rows*math.ceil(columns/32)
        payload = blocks*(16+1)+(total-quantized)*2
        p = row["parameters"]
        expected = {"total":total, "paper_active_excluding_input_embedding":active,
                    "embedding_each":V*d, "attention_per_layer":attention,
                    "single_expert_matrices":expert_weights, "single_expert_biases":expert_biases,
                    "router_and_norm_per_layer":router_norm, "expert_matrix_total":quantized,
                    "matrix_blocks":blocks, "matrix_padding_values":blocks*32-quantized,
                    "conditional_mxfp4_payload_bytes":payload,
                    "conditional_mxfp4_payload_gib":payload/2**30,
                    "conditional_bf16_weight_gib":2*total/2**30}
        assert p == expected
        assert total == prior["total"] and active == prior["paper_active_convention"]
        assert quantized == prior["expert_matrix_parameters"]
        assert p["conditional_mxfp4_payload_gib"] == prior["conditional_mxfp4_gib"]
        # Sum K and V separately for every layer, conditional on the saved capacity.
        cache = row["cache"]
        per_cache_position = cache["batch"]*kw*cache["element_bytes"]
        full = sum(2*cache["tokens"]*per_cache_position for layer in range(L))
        rolling = sum(2*(min(cache["tokens"],c["window"]) if layer%2 == 0 else cache["tokens"])
                      *per_cache_position for layer in range(L))
        assert cache["reference_full_allocation_bytes"] == full
        assert cache["hypothetical_rolling_bytes"] == rolling
        assert cache["reference_full_allocation_gib"] == full/2**30
        assert cache["hypothetical_rolling_gib"] == rolling/2**30
        assert cache["local_layers"] == sum(i%2 == 0 for i in range(L))
        assert cache["full_layers"] == sum(i%2 == 1 for i in range(L))


def verify_quantization(report):
    # Exact fractions avoid deriving expected decoded values with ldexp/bitwise code.
    grid = [Fraction(0),Fraction(1,2),Fraction(1),Fraction(3,2),Fraction(2),Fraction(3),Fraction(4),Fraction(6)]
    n_blocks = 0
    for name,case in report["quantization"].items():
        rows,columns = case["shape"]
        assert [len(x) for x in case["input"]] == [columns]*rows
        per_row = math.ceil(columns/32)
        restored = []
        for inputs,packed_row in zip(case["input"],case["blocks"],strict=True):
            assert len(packed_row) == per_row
            padded = inputs+[0.0]*(per_row*32-columns)
            decoded = []
            for block_index,block in enumerate(packed_row):
                n_blocks += 1
                block_input = padded[32*block_index:32*(block_index+1)]
                largest = max(map(abs,block_input))
                exponent = (0 if largest == 0 else next(e for e in range(-127,128) if largest <= 6*2.0**e))
                assert block["scale_byte"] == exponent+127
                scale = Fraction(2)**exponent
                codes = []
                for byte in block["packed"]:
                    high,low = divmod(byte,16)
                    codes.extend([low,high])
                assert len(codes) == 32
                for source,code in zip(block_input,codes,strict=True):
                    magnitude = grid[code%8]
                    value = (-1 if code//8 else 1)*magnitude*scale
                    decoded.append(float(value))
                    # Exact nearest-neighbor selection on the independently enumerated grid.
                    target = abs(Fraction(source))
                    winner = min(range(8),key=lambda i:(abs(target-grid[i]*scale),grid[i]))
                    expected_code = winner+(8 if source < 0 and winner != 0 else 0)
                    assert code == expected_code
            restored.append(decoded[:columns])
        assert restored == case["decoded"]
        errors = [Fraction(estimate)-Fraction(target) for inputs,outputs in zip(case["input"],restored)
                  for target,estimate in zip(inputs,outputs)]
        close(case["mse"],float(sum(e*e for e in errors)/len(errors)))
        close(case["max_abs_error"],float(max(map(abs,errors))))
        assert case["logical_values"] == rows*columns
        assert case["stored_slots"] == rows*per_row*32
        assert case["padding_values"] == rows*per_row*32-rows*columns
        assert case["payload_bytes"] == rows*per_row*17
        assert case["blocks_per_row"] == per_row
        close(case["effective_payload_bits_per_logical_value"],case["payload_bytes"]*8/(rows*columns))
        if "unchanged_first_31_mse" in case:
            original = report["quantization"]["small"]["input"][0][:31]
            assert case["input"][0][:31] == original
            errs = [(Fraction(b)-Fraction(a))**2 for a,b in zip(original,restored[0][:31])]
            close(case["unchanged_first_31_mse"],float(sum(errs)/31))
    return n_blocks


def verify_sink_and_windows(report):
    for case in report["sink_cases"]:
        n = case["visible_count"]
        close(case["output"],float(Fraction(n,n+1)))
        assert case["weights"] == [1/(n+1)]*n
        assert case["sink_weight"] == 1/(n+1)
        close(case["real_weight_sum"],float(Fraction(n,n+1)))
    # exp(-2000) underflows in Python float; both largest terms remain one.
    assert report["sink_extreme"] == {"weights":[0.0,.5],"sink_weight":.5,"real_weight_sum":.5,"output":2.0}
    for position,actual in report["window_positions"].items():
        p = int(position)
        assert actual == [i for i in range(p+1) if p-i < 128]


def main():
    report = json.loads(SAVED.read_text(encoding="utf-8"))
    assert report["metadata"]["program_sha256"] == sha(LAB/"gpt_oss_evidence.py")
    assert report["metadata"]["model_facts_sha256"] == sha(LAB/"model-facts.json")
    verify_models(report)
    blocks = verify_quantization(report)
    verify_sink_and_windows(report)
    outputs,answers = [],{}
    for name,folder in (("model","models"),("paper","papers"),("lab","labs")):
        path = ROOT/f"research/reading/gpt-oss-drafts/{name}.md"
        if not path.exists():
            path = ROOT/f"docs/zh-cn/{folder}/gpt-oss.md"
        text = path.read_text(encoding="utf-8")
        answers[name] = text.count("<summary>展开解答</summary>")
        assert answers[name] == 6
        for i,code in enumerate(re.findall(r"^```python\n(.*?)^```",text,re.M|re.S),1):
            with tempfile.TemporaryDirectory(prefix="gpt-oss-doc-block-") as tmp:
                source = Path(tmp)/"example.py"
                source.write_text(code,encoding="utf-8")
                run = subprocess.run([sys.executable,"-B","-X","utf8",str(source)],cwd=ROOT,
                                     capture_output=True,text=True,encoding="utf-8",timeout=60)
            assert run.returncode == 0,run.stderr
            outputs.append({"page":name,"block":i,"stdout":run.stdout})
    assert len(outputs) == 7
    expected_outputs = ["[0.3333333333333333, 0.3333333333333333] 2.0\n","0.25\n1.0\n",
                        "[1.0, 2.0]\n","-2 0.00266129\n2 0.242580645\n","4 68 62\n",
                        "[0.0, 0.5] 0.5 2.0\n","9.0 4.50439453125\n"]
    assert [x["stdout"] for x in outputs] == expected_outputs
    tests = subprocess.run([sys.executable,"-B","-X","utf8",str(LAB/"check_examples.py")],cwd=ROOT,
                           capture_output=True,text=True,encoding="utf-8",timeout=60)
    assert tests.returncode == 0,tests.stderr
    assert "Ran 18 tests" in tests.stderr
    result = {"python":sys.version.split()[0],"replay":{"model_ledgers":2,"quantization_cases":4,
              "decoded_blocks":blocks,"sink_cases":4,"window_cases":3,
              "method":"independent shape sums, per-layer cache accounting, exact Fraction grid/nearest decoding and error arithmetic"},
              "code_blocks":outputs,"behavior_tests":tests.stderr,"answer_containers":answers,
              "answer_scope":"counts validate containers only; all 18 explanations were separately reviewed by the author",
              "program_sha256":sha(LAB/"gpt_oss_evidence.py"),"report_sha256":sha(SAVED),
              "unverified":["model weights or generation","upstream quantizer equivalence","GPU allocation/performance","website UI"]}
    target = ROOT/"research/reading/gpt-oss-lab-validation.json"
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"replay":"passed","python_blocks":7,"behavior_checks":18,
                      "answer_containers":18,"report_sha256":result["report_sha256"]}))


if __name__ == "__main__":
    main()
