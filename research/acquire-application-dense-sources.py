"""Acquire bounded primary documents and BGE metadata/configs, never model weights."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import runpy
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/".references/application-dense-sources"
BASE.mkdir(parents=True,exist_ok=True)
TextParser=runpy.run_path(str(ROOT/"research/acquire-application-sparse-sources.py"))["SourceText"]


def fetch(name,url):
    path=BASE/name
    result={"name":name,"url":url,"attempted_utc":datetime.now(timezone.utc).isoformat(),
            "reading_status":"acquisition_only"}
    try:
        assert not path.exists(),"Do not replace fixed bytes"
        request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (book primary source research)"})
        with urllib.request.urlopen(request,timeout=40) as response:
            raw=response.read()
            result.update(final_url=response.url,http_status=response.status,content_type=response.headers.get("Content-Type"))
        if name.endswith(".pdf"):
            assert raw.startswith(b"%PDF"),"Not a PDF"
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        result.update(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                      status="downloaded_not_read")
        if name.endswith(".html"):
            parser=TextParser()
            parser.feed(raw.decode("utf-8"))
            path.with_suffix(".txt").write_bytes("".join(parser.parts).encode("utf-8"))
    except Exception as exc:
        result.update(status="failed",error=type(exc).__name__+": "+str(exc))
    return result


sources=[
    ("sbert-acl-2019.pdf","https://aclanthology.org/D19-1410.pdf"),
    ("dpr-acl-2020.pdf","https://aclanthology.org/2020.emnlp-main.550.pdf"),
    ("faiss-metrics.html","https://github.com/facebookresearch/faiss/wiki/MetricType-and-distances"),
    ("bge-model-metadata.json","https://huggingface.co/api/models/BAAI/bge-small-zh-v1.5?blobs=true"),
]
with ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(lambda row:fetch(*row),sources))
metadata_row=next(row for row in results if row["name"]=="bge-model-metadata.json")
model=None
if metadata_row["status"]=="downloaded_not_read":
    metadata=json.loads((ROOT/metadata_row["path"]).read_text(encoding="utf-8"))
    commit=metadata["sha"]
    available={row["rfilename"]:row for row in metadata["siblings"]}
    desired=["README.md","config.json","tokenizer_config.json","special_tokens_map.json","sentence_bert_config.json",
             "config_sentence_transformers.json","modules.json","1_Pooling/config.json","2_Normalize/config.json"]
    files=[(f"bge-small-zh-v1.5/{name}",f"https://huggingface.co/BAAI/bge-small-zh-v1.5/resolve/{commit}/{name}")
           for name in desired if name in available]
    with ThreadPoolExecutor(max_workers=3) as pool:
        results.extend(pool.map(lambda row:fetch(*row),files))
    model={"model_id":metadata["id"],"commit":commit,"last_modified":metadata.get("lastModified"),
           "desired_missing":[name for name in desired if name not in available],
           "weight_metadata_only":[row for row in metadata["siblings"] if row["rfilename"].endswith((".safetensors",".bin"))],
           "weights_downloaded":False,"inference_performed":False}
record={"acquired_utc":datetime.now(timezone.utc).isoformat(),"sources":results,"model":model}
with (BASE/"acquisition-v1.json").open("xb") as stream:
    stream.write((json.dumps(record,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"sources":[{k:row[k] for k in ["name","status","bytes","sha256","error"] if k in row} for row in results],
                  "model":model},ensure_ascii=False,indent=2))
