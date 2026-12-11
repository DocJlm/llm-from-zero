"""Compare two educational weight simulations with explicit dtypes, reloads and packed codes."""
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha1, sha256
from io import StringIO
from pathlib import Path
from runpy import run_path
from xml.etree import ElementTree
import json
import torch

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT/".references/datawhalechina/llm-algo-leetcode"
ASSETS = ROOT/".references/algo-quant-figures-20261211"
PACKER = ROOT/"labs/53-low-rank-adaptation/quantization.py"
AFFINE = ROOT/"labs/77-affine-quantization/affine_quantization.py"


def fetch_local():
    manifest = json.loads((ROOT/"research/manifests/datawhalechina--llm-algo-leetcode.json").read_bytes())
    blobs = {row["path"]:row["blob_sha"] for row in manifest["files"]}
    records = {}
    def checked(path):
        raw = (UP/path).read_bytes()
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == blobs[path]
        records[path] = dict(blob=blobs[path], sha256=sha256(raw).hexdigest())
        return raw
    page = checked("topic_discussion/quantization/07_visual_assets.md").decode()
    assert page.count("尚未生成") == 4
    images = json.loads((ASSETS/"rendered.json").read_bytes())
    assert len(images)==6
    for r in images:
        assert r["blob"] == blobs[r["path"]]
        svg = (ASSETS/(r["name"]+".svg")).read_bytes()
        png = (ASSETS/(r["name"]+".png")).read_bytes()
        assert sha256(svg).hexdigest() == r["sha256"] and sha256(png).hexdigest() == r["render_sha256"]
        r["linked_from_page"] = r["name"]+".svg" in page
        if r["name"] == "weight_only_compression":
            t = [node.text for node in ElementTree.fromstring(svg).iter() if node.tag.endswith("text")]
            assert sum(bool(row and row.startswith("Best when")) for row in t) == 2
    assert sum(r["linked_from_page"] for r in images) == 2
    ns = {}
    for name in ["25_Quantization_W8A16","26_QLoRA_and_4bit_Quantization",
                 "40_GPTQ_and_AWQ_Weight_Quantization","41_FP8_and_KV_Cache_Quantization"]:
        path = "02_PyTorch_Algorithms/"+name+".ipynb"
        cells = json.loads(checked(path))["cells"]
        order = [7,12,9]
        out = StringIO()
        with redirect_stdout(out):
            for index in order:
                cell = cells[index-1]
                assert cell["cell_type"] == "code"
                exec(compile("".join(cell["source"]),path+"#"+str(index),"exec"),ns)
        assert "✅" in out.getvalue()
        records[path].update(executed_one_based=order, assertions_returned=True,
                             stdout_sha256=sha256(out.getvalue().encode()).hexdigest())
    return ns, dict(commit=manifest["commit"],inputs=records,images=images,lab53=sha256(PACKER.read_bytes()).hexdigest())


def scale_test(ns, exact):
    quant = ns["absmax_quantize"]
    rows = []
    for power in (8,9,10,11):
        values = torch.tensor([1., .25, -.5], dtype=torch.float16) * (2.**-power)
        codes, scale = quant(values)
        safe, multiplier = quant(values.float())
        restored = codes.float()/scale.float()
        reference = safe.float()/multiplier
        step = Fraction(1, (2**power)*127)
        expected = [exact["encode"](Fraction(v), step, 0, -128, 127) for v in values.tolist()]
        assert safe.tolist() == expected
        assert all(abs(float(exact["decode"](c,step,0))-v) < float(step)*1e-5
                   for c, v in zip(expected, reference.tolist(), strict=True))
        assert safe.tolist()==[127,32,-64]
        finite = bool(torch.isfinite(scale))
        assert finite == (power < 10)
        if not finite:
            assert torch.count_nonzero(restored) == 0
        rows.append(dict(power=power, input=values.tolist(), lab77_step=str(step), scale_fp16=scale.item() if finite else "inf",
                         scale_fp32=multiplier.item(), codes_fp16=codes.tolist(), codes_fp32=safe.tolist(),
                         decoded_fp16_scale=restored.tolist(), decoded_fp32_scale=reference.tolist()))
    return rows


def reload_test(ns):
    ctor = ns["W8A16Linear"]
    with_bias = torch.nn.Linear(2,1)
    plain = torch.nn.Linear(2,1,bias=False)
    with torch.no_grad():
        with_bias.weight.copy_(torch.tensor([[1., 0.]]))
        with_bias.bias.fill_(3.)
        plain.weight.copy_(with_bias.weight)
    reused, fresh = ctor(2,1), ctor(2,1)
    x = torch.tensor([[2., 1.]])
    reused.from_float(with_bias)
    first = reused(x).item()
    reused.from_float(plain)
    fresh.from_float(plain)
    assert torch.equal(fresh.weight_int8,reused.weight_int8) and torch.equal(fresh.scale,reused.scale)
    values = [first, reused(x).item(), fresh(x).item(), plain(x).item()]
    assert values == [5.,5.,2.,2.]
    return dict(input=x.tolist(), outputs=values, prior_bias=3, reloaded_bias=reused.bias.item(),
                fresh_bias=fresh.bias.item(), equal_codes_and_scale=True)


def packing_test(ns, exact):
    layer = ns["QLoRALinearSim"](4,3,r=2,alpha=2.)
    with torch.no_grad():
        layer.weight_nf4_indices.copy_(torch.arange(12).reshape(3,4))
        layer.weight_scale.fill_(0.5)
    data = layer.weight_nf4_indices
    nbytes = lambda t:t.numel()*t.element_size()
    codes = data.flatten().tolist()
    lab = run_path(str(PACKER))
    payload = bytes(lab["pack"](codes))
    restored = lab["unpack"](list(payload),len(codes))
    assert restored==codes and nbytes(data)==12 and len(payload)==6
    odd = bytes(lab["pack"](codes[:-1]))
    assert payload==exact["pack_unsigned_nibbles"](codes,7) and odd==exact["pack_unsigned_nibbles"](codes[:-1],7)
    assert lab["unpack"](list(odd),11)==codes[:-1] and odd[-1]&15 == 7
    x = torch.tensor([[1.,2.,3.,4.]])
    ref = layer.nf4_table[torch.tensor(restored).reshape(3,4)]*.5
    assert torch.allclose(layer(x),x @ ref.T) and torch.count_nonzero(layer.lora_B)==0
    return dict(shape=list(data.shape), raw_index_bytes=nbytes(data), expanded_long_bytes=nbytes(data.long()),
                packed_bytes=len(payload), payload_hex=payload.hex(), odd_hex=odd.hex(), float_bytes=nbytes(ref),
                registered_state_bytes={k:nbytes(t) for k,t in layer.state_dict().items()},
                restored_matches=True, zero_branch_forward=layer(x).detach().tolist())


def activation_control(ns):
    ctor = ns["WeightQuantizerSim"]
    weights = torch.tensor([[1.,.33,.67,.18,.125]])
    x = torch.tensor([[1.,2.,4.,8.,16.]])
    y = x.flip(1)
    plain = [ctor(bits=4,group_size=4,method="gptq").fit(weights,a) for a in (x,y)]
    protected = [ctor(bits=4,group_size=4,method="awq",protect_ratio=.05).fit(weights,a) for a in (x,y)]
    assert not torch.equal(plain[0].importance, plain[1].importance)
    assert torch.equal(plain[0].qweight,plain[1].qweight)
    assert torch.equal(plain[0].dequantize(),plain[1].dequantize())
    columns = [p.protected_mask[0].nonzero().flatten().tolist() for p in protected]
    assert columns == [[3,4],[0,4]] and not torch.equal(protected[0].dequantize(),protected[1].dequantize())
    assert all(not p.state_dict() for p in plain+protected)
    return dict(weights=weights.tolist(),inputs=[x.tolist(),y.tolist()],
                plain_codes=plain[0].qweight.tolist(),plain_equal=True,protected_columns=columns,
                protected_outputs=[p.dequantize().tolist() for p in protected],
                buffers={k:t.numel()*t.element_size() for k,t in protected[0].named_buffers()},
                stored_keys=sorted(protected[0].state_dict()))


def cache_control(ns):
    x = torch.tensor([[[1., .5, .25, -.5, 1024., 512., 256.]]])
    sim = ns["FP8KVCacheSim"](fp8_qmax=127,kv_group_size=4)
    sim.fit(x.squeeze(0),x)
    assert sim.fp8_q.dtype==sim.kv_q.dtype==torch.int8
    assert sim.fp8_q.tolist() == [[0,0,0,0,127,64,32]]
    assert sim.kv_q.tolist() == [[[127,64,32,-64,127,64,32]]]
    assert sim.kv_scale.shape == (1,1,2)
    assert sim.kv_scale.tolist()==[[[127.,127./1024.]]]
    return dict(input=x.tolist(),whole=sim.fp8_q.tolist(),grouped=sim.kv_q.tolist(),
                whole_multiplier=sim.fp8_scale.item(),group_multipliers=sim.kv_scale.tolist(),
                whole_restored=sim.dequantize_fp8().tolist(),group_restored=sim.dequantize_kv_cache().tolist(),
                payload_bytes=sim.kv_q.numel()*sim.kv_q.element_size(),
                multipliers_bytes=sim.kv_scale.numel()*sim.kv_scale.element_size(),stored_keys=sorted(sim.state_dict()))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    torch.set_num_threads(1)
    torch.manual_seed(42)
    ns, data = fetch_local()
    exact = run_path(str(AFFINE))
    data.update(torch=str(torch.__version__),device="cpu",seed=42,scale=scale_test(ns,exact),
                lab77=sha256(AFFINE.read_bytes()).hexdigest(),reload=reload_test(ns),storage=packing_test(ns,exact))
    data.update(activations=activation_control(ns),kv=cache_control(ns))
    print(data["activations"],data["kv"])
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(data,indent=2,allow_nan=False)+"\n").encode())
