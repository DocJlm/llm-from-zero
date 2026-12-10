"""Audit the frozen Pythia release schedules, endpoint reports and selected checkpoint bytes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import pickletools
import re
from statistics import median
import struct
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = ROOT / "research/manifests/pythia-release-20261211.json"
CACHE = ROOT / ".references/pythia-family-20261211"
TASK = "lambada_openai"
MATRICES = {
    "0": ("gpt_neox.embed_in.weight", 50304),
    "8": ("gpt_neox.layers.0.attention.query_key_value.weight", 2304),
    "183": ("embed_out.weight", 50304),
}


def check_file(item, cache, fetch):
    rel, spec = item
    path = cache / rel
    if path.exists():
        raw = path.read_bytes()
    elif fetch:
        url = spec["url"]
        headers = {"Accept-Encoding":"identity"}
        if "byte_range" in spec:
            a, b = spec["byte_range"]
            url += f"?slice={a}-{b}"
            headers["Range"] = f"bytes={a}-{b}"
        with urlopen(Request(url,headers=headers), timeout=45) as response:
            if "byte_range" in spec:
                assert response.status==206 and response.headers["Content-Range"]==f"bytes {a}-{b}/{spec['archive_bytes']}"
            raw = response.read(spec["bytes"]+1)
    else:
        raise FileNotFoundError(path)
    assert len(raw)==spec["bytes"] and sha256(raw).hexdigest()==spec["sha256"], rel
    if "blob" in spec:
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==spec["blob"], rel
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        with NamedTemporaryFile(dir=path.parent,delete=False) as temp:
            temp.write(raw)
        Path(temp.name).replace(path)


def check_refs(item, steps):
    name, model = item
    with urlopen(model["refs_url"],timeout=30) as response:
        actual = {r["name"]:r["targetCommit"] for r in json.load(response)["branches"]}
    expected = {"main":model["main"], **model["additional"]}
    expected.update(("step"+str(s),c) for s,c in zip(steps,model["step_commits"],strict=True))
    if actual!=expected:
        raise ValueError(f"Published branch list or commit changed: {name}")


def releases(spec, cache):
    steps = spec["training_steps"]
    assert steps==[0,*[2**i for i in range(10)],*range(1000,143001,1000)]
    configs = {}
    fields = ("num_hidden_layers","hidden_size","num_attention_heads","intermediate_size","vocab_size","max_position_embeddings")
    for name, model in spec["models"].items():
        assert len(model["step_commits"])==len(steps)
        assert all(re.fullmatch("[0-9a-f]{40}",s) for s in [model["main"],*model["step_commits"],*model["additional"].values()])
        assert model["main"]!=model["step_commits"][-1]
        cfg = json.loads((cache/"configs"/(name+".json")).read_bytes())
        signature = {field:cfg[field] for field in fields}
        size = name.split("-")[1]
        assert configs.setdefault(size,signature)==signature
    recipes = sorted((cache/"source/models").glob("*/*.yml"))
    assert len(recipes)==16
    for f in recipes:
        s = f.read_text(encoding="utf8")
        assert re.search(r'"train-iters"\s*:\s*143000\b',s) and re.search(r'"seq-length"\s*:\s*2048\b',s),f
    readme = (cache/"source/README.md").read_text(encoding="utf8")
    tokens = 143000*1024*2048
    assert f"{tokens:,}" in readme
    return dict(repositories=len(spec["models"]),expected_steps=len(steps),recipes=len(recipes),
                original_series_token_budget=tokens,configurations=configs,
                extra_steps={k:v["additional"] for k,v in spec["models"].items() if v["additional"]})


def local_storage(raw):
    header = struct.unpack_from("<I5H3I2H",raw)
    assert header[0]==0x04034B50 and header[3]==0
    length,extra=header[-2:]
    return raw[30:30+length].decode(),30+length+extra


def tensor_keys(data):
    # Inspect a protocol-2 description as symbols. No load/rebuild function is called.
    last=None
    memo={}
    symbols=[]
    literals={"BINUNICODE","GLOBAL","BININT","BININT1","BININT2"}
    for op,value,end in pickletools.genops(data):
        if op.name in ("BINPUT","LONG_BINPUT"):
            memo[value]=last
            continue
        if op.name in ("BINGET","LONG_BINGET"):
            last=memo[value]
        else:
            last=value if op.name in literals else ":"+op.name
        symbols.append(last)
    assert symbols[-1]==":STOP"
    names={}
    for i,name in enumerate(symbols):
        if isinstance(name,str) and name.startswith(("gpt_neox.","embed_out.")):
            assert symbols[i+1:i+5]==["torch._utils _rebuild_tensor_v2",":MARK",":MARK","storage"]
            key=symbols[i+6]
            assert key.isdecimal() and key not in names
            names[key]=name
    assert len(names)==184
    for key,(name,rows) in MATRICES.items():
        i=symbols.index(name)
        assert names[key]==name and symbols[i+5]=="torch HalfStorage"
        assert symbols[i+8:i+18]==[rows*768,":TUPLE",":BINPERSID",0,rows,768,":TUPLE2",768,1,":TUPLE2"]
    return end+1,names


def slices(cache, label, size, sources):
    top=(cache/"headers"/(label+".bin")).read_bytes()
    tail=(cache/"tails"/(label+".bin")).read_bytes()
    assert sources[f"headers/{label}.bin"]["byte_range"]==[0,len(top)-1]
    assert sources[f"tails/{label}.bin"]["byte_range"]==[size-len(tail),size-1]
    name,offset=local_storage(top)
    assert name=="pytorch_model/data.pkl"
    end,names=tensor_keys(top[offset:])
    checksums={}
    samples={}
    with ZipFile(BytesIO(tail)) as archive:
        for key,name in names.items():
            entry=archive.getinfo("pytorch_model/data/"+key)
            checksums[name]=(entry.file_size,entry.CRC)
            if key not in MATRICES:
                continue
            assert entry.compress_type==0 and entry.file_size==MATRICES[key][1]*768*2
            physical=entry.header_offset+size-len(tail)
            if key=="0":
                assert physical>=offset+end and physical<65536
                buf=top[physical:]
            else:
                rel=f"tensor{key}/{label}.bin"
                buf=(cache/rel).read_bytes()
                assert sources[rel]["byte_range"]==[physical,physical+len(buf)-1]
            local,begin=local_storage(buf)
            assert local==entry.filename
            count=16 if key=="0" else 1
            payload=buf[begin:begin+count*768*2]
            assert len(payload)==count*768*2
            samples[key]=sha256(payload).hexdigest()
    return samples,checksums


def weights(spec, cache):
    checkpoints={}
    result={}
    prefixes=("","data-","weight-")
    names=["pythia-160m"]+["pythia-160m-"+prefix+"seed"+str(i) for prefix in prefixes for i in (1,2,3)]
    for step in (0,1,1000):
        for name in names:
            key=f"{name}-step{step}"
            checkpoints[key]=slices(cache,key,spec["archives"][key]["bytes"],spec["files"])
            sample,crc=checkpoints[key]
            base,reference=checkpoints[f"pythia-160m-step{step}"]
            assert crc.keys()==reference.keys()
            result[key]=dict(sample_sha256=sample,equal_to_base={s:sample[s]==base[s] for s in sample},
                             differing_size_or_crc32=sum(v!=reference[k] for k,v in crc.items()),storages=len(crc))
    return result


def endpoints(cache):
    rows=[]; other=[]; signatures=set(); run_settings=set()
    for seed in range(10):
        folder=cache/"reports"/f"pythia-410m-seed{seed}"/"step143000"
        name="EleutherAI/pythia-410m"+(f"-seed{seed}" if seed else "")
        candidates=[]
        for path in sorted(folder.rglob("results_*.json")):
            report=json.loads(path.read_bytes())
            if TASK not in report["results"]:continue
            args=dict(x.split("=",1) for x in report["config"]["model_args"].split(","))
            assert args["revision"]=="step143000"
            rel=path.relative_to(cache/"reports").as_posix()
            score=report["results"][TASK]
            if args["pretrained"]!=name:
                other.append(dict(path=rel,model=args["pretrained"],accuracy=score["acc,none"]))
                continue
            assert report["n-samples"][TASK]=={"original":5153,"effective":5153}
            assert report["n-shot"][TASK]==0 and report["config"]["limit"] is None
            signatures.add(json.dumps(report["configs"][TASK],sort_keys=True))
            run_settings.add((report["git_hash"],report["transformers_version"]))
            accuracy=score["acc,none"]; hits=round(accuracy*5153)
            assert abs(accuracy-hits/5153)<1e-12
            candidates.append(dict(path=rel,correct=hits,accuracy=accuracy,perplexity=score["perplexity,none"]))
        assert candidates
        last=max(candidates,key=lambda x:Path(x["path"]).name)
        assert len({(r["correct"],r["perplexity"]) for r in candidates})==1
        rows.append(dict(seed=seed,matching_reports=len(candidates),**last))
    assert len(signatures)==1 and len(other)==9
    assert all(r["model"]=="EleutherAI/pythia-410m" and r["accuracy"]==rows[0]["accuracy"] for r in other)
    scores=[r["correct"] for r in rows]
    return dict(rows=rows,other_model=other,denominator=5153,median_correct=median(scores),
                median_accuracy=median(scores)/5153,range_correct=[min(scores),max(scores)],
                harness_versions=sorted(run_settings),task_config_sha256=sha256(signatures.pop().encode()).hexdigest())


def states(cache):
    with (cache/"training_maps.tsv").open(encoding="utf8",newline="") as stream:
        table=list(csv.DictReader(stream,delimiter="\t"))
    result={}
    for seed in range(10):
        rows=[r for r in table if int(r["seed"])==seed]
        steps=[int(r["step"]) for r in rows]
        assert len(rows)==27 and steps==sorted(set(steps)) and steps[-1]==143000
        result[seed]=[[steps[i],int(r["state"])] for i,r in enumerate(rows) if i==0 or r["state"]!=rows[i-1]["state"]]
    return result


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run this verifier with Python assertions enabled.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,default=CACHE)
    parser.add_argument("--fetch",action="store_true",help="Fetch missing fixed inputs, including HTTP byte ranges only for weights.")
    parser.add_argument("--live-refs",action="store_true",help="Also compare current mutable refs with the recorded release.")
    parser.add_argument("--output",type=Path,default=Path(__file__).with_suffix(".json"))
    args=parser.parse_args()
    manifest=json.loads(MANIFEST.read_bytes())
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda x:check_file(x,args.cache,args.fetch),manifest["files"].items()))
        if args.live_refs:
            list(pool.map(lambda x:check_refs(x,manifest["training_steps"]),manifest["models"].items()))
    outcome=dict(manifest_sha256=sha256(MANIFEST.read_bytes()).hexdigest(),release=releases(manifest,args.cache),
                 reports=endpoints(args.cache),states=states(args.cache),samples=weights(manifest,args.cache))
    args.output.write_bytes((json.dumps(outcome,ensure_ascii=False,indent=2)+"\n").encode())
    print(outcome["release"]["repositories"],outcome["release"]["original_series_token_budget"],
          outcome["reports"]["median_correct"],len(outcome["samples"]))
