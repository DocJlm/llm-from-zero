"""Read bounded HTTP ranges for five pinned safetensors headers. No model execution."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import re
from urllib.request import Request, urlopen

BASE = Path(".references/smollm-primary")
WORK = Path(".references/smollm-headers-20261209")
NAMES = ("SmolLM2-135M","SmolLM2-360M","SmolLM2-1.7B","SmolLM3-3B")
LIMIT = 131072


def inspect(task):
    key, revision, name = task
    url = f"https://huggingface.co/HuggingFaceTB/{key}/resolve/{revision}/{name}"
    req = Request(url,headers={"Range":f"bytes=0-{LIMIT-1}", "User-Agent":"llm-from-zero/1.0 (course reference check)"})
    with urlopen(req,timeout=30) as response:
        assert response.status == 206 and response.geturl().startswith("https://")
        total = int(re.fullmatch(f"bytes 0-{LIMIT-1}/([0-9]+)",response.headers["Content-Range"])[1])
        data = response.read(LIMIT)
    assert len(data) == LIMIT
    start = 8 + int.from_bytes(data[:8],"little")
    assert 8 < start <= LIMIT
    (WORK/(key+"-"+name+".header")).write_bytes(data[:start])
    meta = json.loads(data[8:start])
    meta.pop("__metadata__",None)
    end = 0
    scalar = 0
    elements = {}
    for t in sorted(meta.values(),key=lambda x:x["data_offsets"][0]):
        n = prod(t["shape"])
        scalar += int(t["shape"]==[])
        kind = t["dtype"]
        a,b = t["data_offsets"]
        assert end == a and b-a == n*{"BF16":2,"F16":2,"F32":4,"U8":1}[kind]
        elements[kind] = elements.get(kind,0)+n
        end = b
    assert start+end==total
    return dict(url=url,at=datetime.now(timezone.utc).isoformat(),range_bytes=LIMIT,
                header_sha256=sha256(data[:start]).hexdigest(),header_bytes=start,
                file_bytes=total,stored_elements=elements,scalars=scalar,tensors=len(meta)), set(meta)


def main():
    assert __debug__
    WORK.mkdir(exist_ok=True,parents=True)
    tasks = []
    models = {}
    for name in NAMES:
        source = (BASE/name/"api.json").read_bytes()
        item = json.loads(source)
        assert item["id"]=="HuggingFaceTB/"+name and re.fullmatch("[a-f0-9]{40}",item["sha"])
        models[name] = dict(revision=item["sha"],api_sha256=sha256(source).hexdigest(),
                            api_elements=item["safetensors"]["total"],headers=[])
        for file in item["siblings"]:
            filename=file["rfilename"]
            if filename.endswith(".safetensors"):
                assert re.fullmatch(r"model(-\d+-of-\d+)?\.safetensors",filename)
                tasks.append((name,item["sha"],filename))
    assert len(tasks)==5
    keys = {k:set() for k in NAMES}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for (name,_,_), (result,names) in zip(tasks,pool.map(inspect,tasks),strict=True):
            assert not keys[name].intersection(names)
            keys[name].update(names)
            models[name]["headers"].append(result)
    for name,record in models.items():
        record["stored"] = sum(sum(h["stored_elements"].values()) for h in record["headers"])
        record["total_bytes"] = sum(h["file_bytes"] for h in record["headers"])
        record["contains_lm_head"] = "lm_head.weight" in keys[name]
        print(name,record["api_elements"],record["stored"],record["total_bytes"],record["contains_lm_head"])
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(models,indent=2)+"\n").encode())


if __name__=="__main__":
    main()
