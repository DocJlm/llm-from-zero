"""Compare the reader calculator with project arrays, configuration and a CPU AdamW step."""
import json
from math import prod
from pathlib import Path
import subprocess
import sys

import torch

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB / "121-small-lm-project"))
from model_v1 import Decoder, expected_parameters


def read(path):
    return json.loads(path.read_bytes())


def nbytes(tensors):
    return sum(t.numel() * t.element_size() for t in tensors)


def small_model():
    profile = read(LAB / "121-small-lm-project/profiles-v1.json")["profiles"]["single_gpu_research"]
    torch.set_num_threads(1)
    torch.manual_seed(1707)
    model = Decoder(profile)
    parameters = list(model.parameters())
    count = sum(p.numel() for p in parameters)
    assert count == expected_parameters(profile)
    optimizer = torch.optim.AdamW(parameters, lr=0.0001, foreach=False)
    assert not optimizer.state
    ids = torch.tensor([[1, 2, 3]])
    logits = model(ids[:, :-1])
    torch.nn.functional.cross_entropy(logits.flatten(0, 1), ids[:, 1:].flatten()).backward()
    optimizer.step()
    states = [optimizer.state[p] for p in parameters]
    assert all(set(s) == {"step", "exp_avg", "exp_avg_sq"} for s in states)
    rows = dict(weights=nbytes(parameters), gradients=nbytes(p.grad for p in parameters),
                optimizer=nbytes(s[k] for s in states for k in ("exp_avg", "exp_avg_sq")))
    assert rows == dict(weights=count*4, gradients=count*4, optimizer=count*8)
    metadata = dict(parameters=count, arrays=len(parameters), step_scalar_bytes=nbytes(s["step"] for s in states))
    optimizer.zero_grad(set_to_none=True)
    assert all(p.grad is None for p in parameters)
    return rows, metadata


def run():
    project = read(LAB / "122-capability-project/contract-v1.json")["research"]
    base = project["expected_unique_parameters_from_config"]
    adapters = project["lora"]["expected_trainable_parameters"]
    spec = read(LAB / "123-assistant-research/results/resource-design-v2/parameters.json")
    shapes = spec["parameters"]
    assert len({p["name"] for p in shapes}) == len(shapes)
    assert all(p["meta"] and prod(p["shape"]) == p["numel"] for p in shapes)
    count = sum(prod(p["shape"]) for p in shapes)
    source = read(LAB / "123-assistant-research/results/resource-design-v2/report.json")
    assert count == source["parameter_count"]
    rows, actual = small_model()
    cases = []
    def add(name, config, expected):
        cases.append(dict(name=name, config=config, expected=expected))
    full = dict(mode="full", weightBits=32, gradientBits=32, optimizerBytes=8)
    add("1707 CPU step", dict(full, parametersB=actual["parameters"]/1e9), rows)
    for ranks in (1, 4):
        add(f"1708 full / {ranks}", dict(full, parametersB=base/1e9, ranks=ranks),
            dict(weights=4*base, gradients=4*base, optimizer=8*base))
        add(f"1708 LoRA / {ranks}", dict(full, mode="adapter", parametersB=base/1e9,
            ranks=ranks, adapterMillions=adapters/1e6, adapterBits=32),
            dict(weights=4*base, adapter=4*adapters, gradients=4*adapters, optimizer=8*adapters))
    for item in source["cases"]:
        bits = {"float32":32, "bfloat16":16}[item["dtype"]]
        positions = item["sequence_positions"]
        kv = 2*28*2*128*positions*item["batch"]*item["beams"]*(bits//8)
        assert (kv, count*(bits//8)) == (item["kv_cache_element_bytes"], item["parameter_storage_bytes"])
        add(f"1709 {bits} bits / {positions}", dict(mode="inference", parametersB=count/1e9,
            weightBits=bits, kvBits=bits, layers=28, kvHeads=2, headDim=128, context=positions,
            sequences=item["batch"]*item["beams"]), dict(weights=count*(bits//8), kv=kv))
    program = """
    import {readFileSync} from 'node:fs'
    import {estimateMemory} from './docs/.vitepress/theme/utils/memory-estimate.mjs'
    console.log(JSON.stringify(JSON.parse(readFileSync(0,'utf8')).map(config => {
      const {rows,tensorBytes} = estimateMemory(config)
      return {items:Object.fromEntries(rows.map(r=>[r.key,r.bytes])),total:tensorBytes}
    })))
    """
    js = subprocess.run(["node", "--input-type=module", "-e", program], cwd=ROOT,
                        input=json.dumps([c["config"] for c in cases]), text=True,
                        capture_output=True, check=True)
    for case, result in zip(cases, json.loads(js.stdout), strict=True):
        assert result["items"] == case["expected"], case
        assert result["total"] == sum(case["expected"].values())
        case["bytes"] = result["total"]
    guide = (ROOT / "docs/zh-cn/resources/memory-ledger.md").read_text(encoding="utf8")
    for figure in [cases[i]["bytes"] for i in (0,1,2)] + [count*4, source["cases"][0]["kv_cache_element_bytes"]]:
        assert str(figure) in guide, figure
    result = dict(small_model=actual, torch=str(torch.__version__), project_1708_source="fixed contract",
                  project_1709=dict(unique_shapes=len(shapes), aliases=spec["shared_aliases"]), cases=cases,
                  scope="1707 CPU two target positions, one FP32 AdamW update. Accounting excludes step counters, activations and workspace. 1708/1709 are arithmetic. No GPU performance measurement.")
    (HERE/"capstone-memory.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
    print(actual, len(cases))


if __name__ == "__main__":
    assert __debug__
    run()
