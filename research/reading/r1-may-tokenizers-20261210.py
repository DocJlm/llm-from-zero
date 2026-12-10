"""Compare the published May tokenizer files and encode fixed strings on CPU without loading weights."""
from hashlib import sha256
import json
from pathlib import Path

import tokenizers
from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
REF = HERE.parents[1]/".references/r1-distill-geometry/may-0528"
REVISIONS = {"student":"6e8885a6ff5c1dc5201574c8fd700323f23c25fa",
             "teacher":"4236a6af538feda4548eca9ab308586007567f52",
             "base":"49e3418fbbbca6ecbdf9608b4d22e5a407081db4"}
PROMPTS = ["把书放回架上。","A1 + A2 = 3","A\u0301","Á","<｜begin▁of▁sentence｜>","<｜end▁of▁sentence｜>"]


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check():
    results, configs, models, backends = {}, {}, {}, {}
    for role, revision in REVISIONS.items():
        directory = REF/role
        meta = load(directory/"metadata.json")
        assert meta["sha"] == revision
        tokenizer_file = directory/"tokenizer.json"
        config_file = directory/"tokenizer_config.json"
        saved = load(tokenizer_file)
        models[role] = saved["model"]
        configs[role] = load(config_file)
        backend = Tokenizer.from_file(str(tokenizer_file))
        backends[role] = backend
        results[role] = dict(model=meta["id"],revision=revision,
            tokenizer_sha256=digest(tokenizer_file),config_sha256=digest(config_file),
            vocab=len(models[role]["vocab"]),merges=len(models[role]["merges"]),
            added_records=len(saved["added_tokens"]),add_bos_token=configs[role]["add_bos_token"])
    assert configs["student"].keys() == configs["teacher"].keys()
    different = sorted(k for k,v in configs["student"].items() if v != configs["teacher"][k])
    assert different == ["add_bos_token"]
    assert models["base"] == models["student"] and models["student"] != models["teacher"]
    samples = []
    for text in PROMPTS:
        ids = {key:t.encode(text,add_special_tokens=False).ids for key,t in backends.items()}
        decoded = {key:t.decode(ids[key],skip_special_tokens=False) for key,t in backends.items()}
        samples.append(dict(text=text,ids=ids,decoded=decoded))
    assert samples[0]["ids"]["base"] == samples[0]["ids"]["student"] != samples[0]["ids"]["teacher"]
    assert samples[0]["decoded"] == dict.fromkeys(backends,PROMPTS[0])
    assert all(len(samples[-2]["ids"][key])==1 for key in ("student","teacher"))
    assert samples[-2]["ids"]["student"] != samples[-2]["ids"]["teacher"]
    config = load(REF/"config.json")
    geometry = {k:config[k] for k in ("model_type","num_hidden_layers","num_attention_heads","num_key_value_heads","head_dim")}
    card = (REF/"README.md").read_text(encoding="utf8")
    assert all(s in card for s in ("Qwen3 8B Base","16 responses per query","12K tokens","23K tokens"))
    return dict(releases=results, changed_config_keys_student_teacher=different,student_bpe_equals_base=True,
                backend_version=tokenizers.__version__,add_special_tokens=False,samples=samples,student_config=geometry,
                source_hashes={name:digest(REF/name) for name in ("README.md","config.json","news.html")})


if __name__ == "__main__":
    result=check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    for row in result["samples"]:
        print(row["text"],row["ids"],row["decoded"])
