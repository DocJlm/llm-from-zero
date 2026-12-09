"""Read only length fields and JSON headers. Refuse unbounded HTTP responses."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import Request,urlopen
from part17_reader_zip import ROOT,read,digest,write

WORK=ROOT/".references/music3-model-inventory-20261209"
CACHE=ROOT/".references/minimax-music3-primary-v1"
CARD=ROOT/".references/minimax-h3-primary-v1/music3/hf"
MANIFEST=ROOT/"research/manifests/music3-model-headers-20261209.json"
REV="fbdf52fbaaca799592917417eb05f1899f1255ec"
BASE="https://huggingface.co/MiniMaxAI/MiniMax-Music3/resolve/"+REV+"/"


def get(url,start,end):
    req=Request(url,headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity",
                             "User-Agent":"llm-from-zero/1.0 (metadata review)"})
    with urlopen(req,timeout=35) as response:
        if response.status!=206 or not response.geturl().startswith("https://"):
            raise ValueError("server did not confirm partial content")
        reported=response.headers.get("Content-Range","")
        match=re.fullmatch(f"bytes {start}-{end}/([0-9]+)",reported)
        if not match:
            raise ValueError("unexpected content range "+reported)
        data=response.read(end-start+1)
        assert len(data)==end-start+1
        return data,int(match[1])


def load_record(key):
    assert re.fullmatch(r"[a-z_]+/[A-Za-z0-9_.-]+\.safetensors",key)
    path=WORK/(key+".header")
    receipt=path.with_suffix(".receipt.json")
    if receipt.exists():
        record=read(receipt)
        assert record["sha256"]==digest(path) and record["url"]==BASE+key
        return record
    prefix,size=get(BASE+key,0,7)
    length=int.from_bytes(prefix,"little")
    assert 1<length<=512*1024 and length+8<size
    header,full=get(BASE+key,8,7+length)
    assert full==size and isinstance(json.loads(header),dict)
    raw=prefix+header
    path.parent.mkdir(exist_ok=True,parents=True)
    if path.exists():
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as stream:stream.write(raw)
    record=dict(name=key,url=BASE+key,received=datetime.now(timezone.utc).isoformat(),
                cache=path.relative_to(ROOT).as_posix(),sha256=sha256(raw).hexdigest(),
                header_bytes=len(raw),file_bytes=size,content_ranges=[[0,7],[8,7+length]],status=[206,206])
    write(receipt,record)
    return record


def supplemental():
    # Both resources are small JSON documents, separate from the ranged weight metadata.
    urls={"alternate-index.json":BASE+"qwen_7B/qwen_7B/model.safetensors.index.json",
          "api-revision.json":"https://huggingface.co/api/models/MiniMaxAI/MiniMax-Music3/revision/"+REV+"?blobs=true"}
    for key,url in urls.items():
        path=WORK/key
        if not path.exists():
            with urlopen(url,timeout=35) as r:
                assert r.status==200
                raw=r.read(1024*1024+1)
            assert len(raw)<=1024*1024 and isinstance(json.loads(raw),dict)
            with path.open("xb") as target:target.write(raw)
        assert isinstance(read(path),dict)


def main():
    meta=CACHE/"hf-meta-current.json"
    assert digest(meta)==next(row["sha256"] for row in read(ROOT/"research/manifests/minimax-music3-primary-v1.json")["sources"] if row["path"]==meta.relative_to(ROOT).as_posix())
    api=read(meta)
    assert api["sha"]==REV and api["id"]=="MiniMaxAI/MiniMax-Music3"
    module=read(CARD/"modular_model_index.json")
    paths={v[2]["subfolder"] for k,v in module.items() if not k.startswith("_")}
    names=sorted(row["rfilename"] for row in api["siblings"] if row["rfilename"].endswith(".safetensors")
                 and row["rfilename"].split("/")[0] in paths)
    assert len(names)==9
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(load_record,n) for n in names]
        done=[]
        for n,j in zip(names,jobs,strict=True):
            try:
                result=j.result()
                done.append(result)
                print(n,result["header_bytes"],result["file_bytes"],flush=True)
            except Exception as exc:
                print(n,type(exc).__name__,str(exc).split("?")[0][:140],flush=True)
    assert len(done)==len(names)
    supplemental()
    write(MANIFEST,dict(revision=REV,metadata_sha256=digest(meta),includes=sorted(paths),
          excludes="No alternate qwen_7B tree, optimizer, tensor payloads, examples or media.",
          scope="Only eight-byte lengths and JSON headers. Checksums apply to both fields together, never full files.",files=done))


if __name__=="__main__":
    assert __debug__
    main()
