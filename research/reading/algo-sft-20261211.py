"""Read frozen exercise cells and compare target alignment and adapter restoration on CPU."""
from contextlib import redirect_stdout
from hashlib import sha1, sha256
from io import StringIO
import json
import math
from pathlib import Path
from runpy import run_path
import sys

import torch

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".references/datawhalechina/llm-algo-leetcode"
ASSETS = ROOT / ".references/algo-sft-figures-20261211"
LOW = ROOT / "labs/53-low-rank-adaptation"
SFT = ROOT / "labs/54-small-sft"


def read_files():
    m = json.loads((ROOT/"research/manifests/datawhalechina--llm-algo-leetcode.json").read_bytes())
    blobs = {r["path"]:r["blob_sha"] for r in m["files"]}
    records = {}
    def verify(path):
        raw = (SOURCE/path).read_bytes()
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == blobs[path]
        records[path] = dict(blob=blobs[path], sha256=sha256(raw).hexdigest())
        return raw
    topic = "topic_discussion/fine_tuning_training/06_visual_assets.md"
    assert verify(topic).decode().count("尚未生成") == 4
    images = json.loads((ASSETS/"rendered.json").read_bytes())
    assert len(images) == 4
    for row in images:
        assert row["blob"] == blobs[row["path"]]
        for ext, key in [(".svg", "sha256"), (".png", "render_sha256")]:
            assert sha256((ASSETS/(row["name"]+ext)).read_bytes()).hexdigest() == row[key]
    ns = {}
    for name in ["09_SFT_Training_Loop", "10_LoRA_Tutorial"]:
        path = "02_PyTorch_Algorithms/"+name+".ipynb"
        cells = json.loads(verify(path))["cells"]
        record = records[path]
        record["order_one_based"] = [7, 12, 9]
        output = StringIO()
        with redirect_stdout(output):
            for index in record["order_one_based"]:
                cell = cells[index-1]
                assert cell["cell_type"] == "code"
                exec(compile("".join(cell["source"]), path+"#"+str(index), "exec"), ns)
        assert "All Tests Passed!" in output.getvalue()
        record.update(assertions_returned=True, stdout_sha256=sha256(output.getvalue().encode()).hexdigest())
    return ns, dict(commit=m["commit"], files=records, images=images)


def alignment(ns):
    build, loss = ns["build_sft_data"], ns["compute_sft_loss"]
    ids, mask, labels = build([1, 2], [3], eos_id=4, max_len=5)
    scores = torch.zeros(1, 5, 5, dtype=torch.float64, requires_grad=True)
    value = loss(scores, labels[None], mask[None])
    value.backward()
    positions = torch.where(scores.grad[0].abs().sum(-1) > 0)[0].tolist()
    assert positions == [1, 2] and abs(value.item()-math.log(5)) < 1e-14
    assert labels.tolist() == [-100, -100, 3, 4, -100]
    edge = []
    for prompt in [[], [1]]:
        x, m, y = build(prompt, [3], max_len=3)
        try:
            nll = loss(scores.detach()[:, :3], y[None], m[None]).item()
        except ValueError as exc:
            assert "没有任何有效监督" in str(exc)
            nll = None
        edge.append(dict(prompt=prompt, labels=y.tolist(), targets_after_shift=int((y[1:] != -100).sum()), loss=nll))
    assert edge[0]["loss"] is None and edge[1]["loss"] == value.item()
    # The textbook keeps a conversation-start token and assistant role before answer content.
    lab = run_path(str(SFT/"protocol.py"))
    examples = json.loads((SFT/"data/dialogues.json").read_bytes())
    vocabulary = json.loads((SFT/"vocabulary.json").read_bytes())
    rows = lab["make_samples"](examples, vocabulary)
    compared = []
    for row in rows["train"]:
        if len(row["answers"]) != 1:
            continue
        answer, = row["answers"]
        tokens = answer["gold_ids"]
        assert tokens[-1] == lab["EOT"]
        x, m, y = build(answer["prompt"], tokens[:-1], eos_id=lab["EOT"], max_len=len(row["full_ids"]))
        assert x.tolist() == row["full_ids"] and y[1:].tolist() == row["assistant_only"]
        assert m.all() and sum(v!=-100 for v in row["assistant_only"]) == len(tokens)
        compared.append([row["id"], len(tokens)])
    assert compared
    return dict(ids=ids.tolist(), attention=mask.tolist(), labels=labels.tolist(), nonzero_score_rows=positions,
                uniform_loss=value.item(), one_token_response=edge, single_turn_train=compared)


def adapter(ns):
    create = ns["LoRALinear"]
    layer = create(2, 1, r=1, lora_alpha=1).double().eval()
    x = torch.tensor([[1., 2.]], dtype=torch.float64)
    with torch.no_grad():
        layer.linear.weight.copy_(torch.tensor([[2., 3.]]))
        layer.lora_A.copy_(torch.tensor([[1., -1.]]))
    layer(x).sum().backward()
    a, b = layer.lora_A.grad.tolist(), layer.lora_B.grad.tolist()
    assert a == [[0., 0.]] and b == [[-1.]] and layer.linear.weight.grad is None
    with torch.no_grad():
        layer.lora_B.fill_(2.)
        base = layer.linear(x).item()
        before = layer(x).item()
        layer.merge_weights()
        once = layer(x).item()
        layer.merge_weights()
        twice = layer(x).item()
        restored = create(2, 1, r=1, lora_alpha=1).double().eval()
        record = layer.state_dict()
        assert "merged" not in record
        restored.load_state_dict(record)
        loaded = restored(x).item()
        assert not restored.merged and [base, before, once, twice, loaded] == [8., 6., 6., 6., 4.]
    sys.path.insert(0, str(LOW))
    try:
        lab = run_path(str(LOW/"adaptation.py"))
    finally:
        sys.path.pop(0)
    f = lab["fixture"]()
    state = lab["values"](f, "diagnostic")
    scales = lab["scales"](f)
    merged = lab["artifact"](state, scales, "merged_deployment", f)
    base_state = lab["values"](f)
    loaded_state = lab["restore"](merged, base_state)
    expected = lab["forward"](lab["tensors"](state), scales)
    observed = lab["forward"](lab["tensors"](loaded_state), scales)
    diff = max((a-b).abs().max().item() for a, b in zip(expected, observed, strict=True))
    assert diff < 1e-14
    try:
        lab["restore"](merged, base_state, adding_adapter=True)
    except ValueError as exc:
        assert "cannot add an adapter" in str(exc)
    else:
        raise AssertionError("merged state accepted a second adapter")
    return dict(grad_A_at_zero_B=a, grad_B=b, base=base, unmerged=before, merge_once=once, merge_twice=twice,
                state_keys=sorted(record), load_into_fresh=loaded, lab53_mode=merged["mode"],
                lab53_max_abs=diff, lab53_second_adapter_rejected=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    torch.set_num_threads(1)
    torch.manual_seed(53154)
    ns, sources = read_files()
    files = [LOW/name for name in ("adaptation.py", "fixture.json", "scalar_oracle.py", "quantization.py")]
    files.extend(SFT/name for name in ("protocol.py", "data/dialogues.json", "vocabulary.json"))
    report = dict(inputs=sources, local={f.relative_to(ROOT).as_posix():sha256(f.read_bytes()).hexdigest() for f in files},
                  device="cpu", torch=str(torch.__version__), seed=53154, alignment=alignment(ns), adapter=adapter(ns))
    print(report["alignment"], report["adapter"])
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+"\n").encode())
