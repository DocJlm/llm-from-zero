"""Bounded editorial arithmetic and printed snippets; no Lab53 suite or FD run."""
from contextlib import redirect_stdout
from fractions import Fraction as F
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = [ROOT / "research/reading/adaptation-drafts/lora-low-rank-updates.md",
            ROOT / "research/reading/adaptation-drafts/qlora-quantized-base.md"]
OUT = ROOT / "research/reading/adaptation-editor-review-checks.json"


def main():
    snippets, chapters = [], []
    variables = []
    for path in CHAPTERS:
        raw = path.read_text(encoding="utf-8")
        chapters.append({"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path.read_bytes()).hexdigest(),
                         "questions": len(re.findall(r"^### [1-6]\. ", raw, re.M)),
                         "answers": raw.count("<details><summary>查看解答</summary>")})
        for index, block in enumerate(re.findall(r"^```python\n(.*?)^```", raw, re.M | re.S), 1):
            stream, namespace = StringIO(), {"__name__": "__editorial_snippet__"}
            with redirect_stdout(stream):
                exec(compile(block, f"{path.name}:block{index}", "exec"), namespace)
            snippets.append({"chapter": path.name, "block": index, "stdout": stream.getvalue(),
                             "sha256": sha256(block.encode()).hexdigest()})
            variables.append(namespace)

    checks = []
    def check(name, success, details):
        assert success, name
        checks.append({"name": name, "passed": True, "details": details})
    check("twelve_answers", all(row["questions"] == row["answers"] == 6 for row in chapters), chapters)
    check("three_printed_blocks", len(snippets) == 3, 3)
    torch_case, nf4, dq = variables
    check("lora_first_row", torch_case["logits"][0].detach().tolist() == [.5, -.125, .09375], [.5, -.125, .09375])
    check("lora_printed_loss", "1.102476239" in snippets[0]["stdout"] and "1.098485805" in snippets[0]["stdout"], snippets[0]["stdout"])
    check("nf4_hand_codes", nf4["codes"] == [0, 4, 7, 15] and nf4["packed"] == [4, 127], nf4["codes"])
    check("double_quantization_codes", dq["codes"] == [25, 41, 176, 255], dq["codes"])
    check("dq_first_scale", dq["restored"][0] == F(26215, 25600), str(dq["restored"][0]))
    check("lora_exercise1", [r * 7 for r in [1, 2]] == [7, 14] and [12 + r * 7 for r in [1, 2]] == [19, 26], {"adapter": [7, 14], "total": [19, 26]})
    p0 = math.exp(.5) / sum(math.exp(v) for v in [.5, -.125, .09375])
    check("lora_exercise2_denominator", math.isclose(((p0 - 1) / 6) / ((p0 - 1) / 5), 5 / 6), {"probability": p0, "gradient": (p0 - 1) / 5})
    check("lora_exercise5", (3 * F(6, 5) + 2 * F(4, 5)) / 5 == F(26, 25), {"correct": 1.04, "wrong": 1.0})
    check("gqa_adapter_ledger", sum(2 * (a + b) for a, b in [(8, 8), (4, 8), (4, 8), (8, 8)]) == 112, 112)
    check("two_layer_parameter_ledger", 4*4+4+3*4+3 == 35 and 1*(4+4)+2*(4+3) == 22, {"base": 35, "adapter": 22})
    check("qlora_exercise1", [(0 << 4) | 7, (15 << 4) | 7] == [0x07, 0xf7], ["07", "f7"])
    e1, e2 = [F(1, 10), F(-1, 10)], [F(-1, 20), F(1, 20)]
    m1 = sum(x*x for x in e1)/2
    m2 = sum(x*x for x in e2)/2
    cross = sum(2*x*y for x, y in zip(e1, e2))/2
    total = sum((x+y)**2 for x, y in zip(e1, e2))/2
    check("qlora_exercise3", [m1, m2, cross, total] == [F(1, 100), F(1, 400), F(-1, 100), F(1, 400)], [str(v) for v in [m1,m2,cross,total]])
    check("qlora_exercise5", 16//2+4 == 12 and 16//2+1+4+4 == 17, {"nf4_bytes": 12, "dq_bytes": 17})
    check("dq_amortized_bits", F(4)+F(8, 64)+F(32, 64*256) == F(2113, 512), 4.126953125)

    # Independent aggregate arithmetic: sixteen square matrices plus twelve FFN matrices.
    square, ffn = 256*256, 256*768
    nq = 16*square + 12*ffn
    nf = 2*1024*256 + 9*256
    na = 16*8*(256+256) + 12*8*(256+768)
    packing = nq//2
    scales = 16*(square//64 + 4*(square//64//256) + 4) + 12*(ffn//64 + 4*(ffn//64//256) + 4)
    core = packing + scales + 2*nf + 12*na
    check("qlora_parameter_table", (nq, nf, na) == (3407872, 526592, 163840), [nq,nf,na])
    check("qlora_storage_table", (packing, scales, core) == (1703936, 54192, 4777392), {"packing": packing, "scales": scales, "core": core, "codebooks": (16+256)*4})
    check("qlora_activation_examples", 2*128*1024*2 == 524288 and ffn*2 == 393216, {"one_logit_array": 524288, "one_ffn_matrix": 393216})
    check("qlora_block_tail", math.ceil(16449/64) == 258 and divmod(258,256) == (1,2), {"first_blocks":258, "second_partition":[256,2]})
    shown = [F(".000644518609"), F(".000000559961"), F("-.000000347796"), F(".000644730773")]
    check("rounded_mse_table", abs(sum(shown[:3])-shown[3]) <= F(2,10**12), {"rounded_sum_residual": str(sum(shown[:3])-shown[3])})
    # A fixed, shared dropout diagonal can itself be absorbed into a matrix; it is not ordinary eval merge.
    w, ba, mask = [[1,0],[0,1]], [[2,3],[4,5]], [0,F(4,3)]
    fixed = [[w[i][j]+ba[i][j]*mask[j] for j in range(2)] for i in range(2)]
    eval_merge = [[w[i][j]+ba[i][j] for j in range(2)] for i in range(2)]
    check("fixed_mask_merge_wording_counterexample", fixed != eval_merge, {"fixed_mask_matrix": [[str(x) for x in row] for row in fixed], "ordinary_eval_matrix": eval_merge})

    report={"passed": True, "chapters": chapters, "checks": checks, "check_count": len(checks), "snippets": snippets,
            "scope": "Printed snippets and independent scalar/rational editorial arithmetic; no Lab53 suite, 335-coordinate finite differences, model quality or hardware benchmark."}
    data = json.dumps(report, ensure_ascii=False, indent=2)+"\n"
    if OUT.exists():
        assert OUT.read_text(encoding="utf-8") == data, "Existing review report differs; preserve it."
        state="verified_existing_identical"
    else:
        OUT.write_text(data,encoding="utf-8")
        state="created"
    print(json.dumps({"state":state,"passed":True,"checks":len(checks),"blocks":len(snippets)}))


if __name__ == "__main__":
    main()
