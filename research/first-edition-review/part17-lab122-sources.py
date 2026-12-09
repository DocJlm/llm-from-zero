"""Check metadata identities and recompute parameter arithmetic for the frozen design."""
from pathlib import Path
from part17_reader_zip import ROOT, read, write, digest

if not __debug__:
    raise RuntimeError("enable assertions")
verified = {}
for key in ("sources","public-runtime"):
    index = ROOT/f"research/manifests/capability-project-{key}-v1.json"
    files = read(index)["files"]
    for item in files:
        f = ROOT/item["path"]
        assert digest(f) == item["sha256"] and f.stat().st_size == item["bytes"]
    verified[index.name] = dict(sha256=digest(index), members=len(files))
config = read(ROOT/".references/capability-project-v1/qwen-config.json")
assert config == read(ROOT/".references/capability-project-public-v1/tokenizer/config.json")
assert not config["attention_bias"] and config["tie_word_embeddings"]
h,mid,r = config["hidden_size"],config["intermediate_size"],8
d,n = config["head_dim"],config["num_hidden_layers"]
q,kv = d*config["num_attention_heads"],d*config["num_key_value_heads"]
shapes = [(h,q),(h,kv),(h,kv),(q,h),(h,mid),(h,mid),(mid,h)]
adapters = [r*(x+y) for x,y in shapes]
norms = 2*h+2*d
base = n*(sum(x*y for x,y in shapes)+norms)+h+config["vocab_size"]*h
assert (n*len(shapes),sum(adapters),n*sum(adapters),base) == (196,180224,5046272,596049920)
files = [
    ".references/adaptation-primary/lora-v2/page-004.txt",
    ".references/capability-project-v1/learns-forgets-v2.txt",
    ".references/training-systems-ddp/pytorch/torch/nn/parallel/distributed.py",
    "labs/122-capability-project/cpu_model_v1.py", "labs/122-capability-project/public_steps_v1.py"]
result = dict(verified=verified, other_inputs={f:digest(ROOT/f) for f in files},
              shapes_in_out=shapes, adapter_parameters=adapters, layer_norm_parameters=norms,
              rank=r,layers=n, trainable=n*sum(adapters),base=base,
              scope="fixed configuration and parameter arithmetic only; no model execution")
print(base,n*sum(adapters))
write(Path(__file__).with_suffix(".json"),result)
