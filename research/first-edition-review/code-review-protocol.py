"""Relate actual copy payloads to the frozen Qwen tokenizer and the SSE parser from the download."""
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import json
import os
import sys
import tokenizers
import unicodedata

os.environ["TOKENIZERS_PARALLELISM"]="false"
fence=import_module("reader-code-blocks")
current=import_module("code-review-blocks")
HERE,ROOT,digest=fence.HERE,fence.ROOT,fence.digest
PROMPTS="labs/91-grounded-answers/results/reference-v1/prompts"
CLIENT="labs/80-model-service/client.py"
QWEN=("model-qwen3","course-retrieval-grounded-answers")
SSE="course-inference-model-service"
TARGETS={*QWEN,SSE}
ZIP=ROOT/"docs/public/labs"


def read_json(path):
    return json.loads(path.read_bytes())


def locate():
    """Find only the protocol examples in the current rendering source."""
    pages=json.loads(fence.git("show",current.HEAD+":"+fence.CAT))
    inputs=[p for p in pages if p["id"] in TARGETS]
    result={}
    old=read_json(HERE/"reader-code-blocks.json")
    prior={q["id"]:q for q in old["rows"] if q["id"] in TARGETS}
    for page,data in fence.sources(current.HEAD,inputs):
        key=page["id"]
        before=prior[key]["blocks"]
        blocks=[b for b in fence.blocks(data) if b[0]!="mermaid"]
        for i,(lang,code,*_) in enumerate(blocks):
            if lang=="text" and code.endswith("\n\n"):
                assert key not in result
                assert before[i]["source"]==digest(code.encode())
                assert before[i]["copied"]==digest(code[:-2].encode())
                result[key]=code
    assert result.keys()==TARGETS
    return result


def prefixes(source):
    prefix=source[QWEN[0]]
    assert prefix==source[QWEN[1]]=="<|im_start|>assistant\n<think>\n\n</think>\n\n"
    cfg=read_json(ROOT/"labs/91-grounded-answers/config.json")
    assert cfg["model"]["revision"]=="c1899de289a04d12100db370d81485cdf75e47ca"
    folder=ROOT/cfg["model"]["directory"]
    for row in cfg["model_files"]:
        f=ROOT/row["path"]
        assert folder==f.parent and digest(f.read_bytes())==row["sha256"]
    template=read_json(folder/"tokenizer_config.json")["chat_template"]
    assert "enable_thinking is defined and enable_thinking is false" in template
    assert "{{- '<|im_start|>assistant\\n' }}" in template and "{{- '<think>\\n\\n</think>\\n\\n' }}" in template
    codec=tokenizers.Tokenizer.from_file(str(folder/"tokenizer.json"))
    rows=[]
    archive=ZIP/"application-retrieval/application-retrieval.zip"
    with ZipFile(archive) as z:
        files=sorted((ROOT/PROMPTS).glob("R*.txt"))
        assert len(files)==13
        for f in files:
            raw=z.read(f"application-retrieval/{PROMPTS}/{f.name}")
            assert raw==f.read_bytes()
            prompt=raw.decode()
            assert prompt.endswith(prefix)
            packet_path=f"labs/91-grounded-answers/results/reference-v1/packets/{f.stem}.json"
            packet_bytes=z.read("application-retrieval/"+packet_path)
            assert packet_bytes==(ROOT/packet_path).read_bytes()
            packet=json.loads(packet_bytes)
            assert packet["status"]=="ready" and packet["encoding"]["rendered"]==prompt
            assert not packet["generation_executed"]
            states=[]
            for n in range(3):
                text=prompt[:-2]+"\n"*n
                ids=codec.encode(text,add_special_tokens=False).ids
                decoded=codec.decode(ids,skip_special_tokens=False)
                assert decoded==unicodedata.normalize("NFC",text)
                assert (decoded!=text)==(f.stem=="R13")
                if f.stem=="R13":
                    assert "Cafe\u0301" in text and "Caf\u00e9" in decoded and len(decoded)+1==len(text)
                states.append(ids)
            no,single,both=states
            assert both==packet["encoding"]["input_ids"] and len(both)==packet["encoding"]["input_tokens"]
            assert single==no+[198] and both==no+[271] and no[-1]==151668
            rows.append(dict(file=f.name,sha256=digest(raw),packet=digest(packet_bytes),
                             decoded_identical=decoded==prompt,original_chars=len(prompt),decoded_chars=len(decoded),
                             lengths=[len(x) for x in states],
                             last_ids=[x[-1] for x in states],id_hashes=[digest(json.dumps(x).encode()) for x in states]))
    assert rows[0]["file"]=="R01.txt" and rows[0]["lengths"]==[359,360,360]
    return dict(tokenizers=tokenizers.__version__,model=cfg["model"]["id"],revision=cfg["model"]["revision"],
                file_hashes={Path(r["path"]).name:r["sha256"] for r in cfg["model_files"]},rows=rows,
                archive=digest(archive.read_bytes()),forward=False)


def stream(source):
    raw=source[SSE].encode()
    assert raw.endswith(b"data: [DONE]\n\n")
    file=ROOT/CLIENT
    archive=ZIP/"inference-experiments/inference-experiments.zip"
    with ZipFile(archive) as z:
        assert z.read("inference-experiments/"+CLIENT)==file.read_bytes()
    assert file.read_bytes()==fence.git("show",current.HEAD+":"+CLIENT)
    sys.path.insert(0,str(file.parent))
    client=import_module("client")
    assert Path(client.__file__).resolve()==file.resolve()
    rows=[]
    for ending in [b"\n",b"\r\n",b"\r"]:
        for n in range(3):
            wire=raw[:-2].replace(b"\n",ending)+ending*n
            all_events=list(client.sse_events([wire]))
            assert len(all_events)==4+int(n==2)
            assert (all_events[-1]==("message","[DONE]"))==(n==2)
            for cut in range(len(wire)+1):
                assert list(client.sse_events([wire[:cut],wire[cut:]]))==all_events
            assert list(client.sse_events([bytes([b]) for b in wire]))==all_events
            state=client.ChatStream()
            for event,data in all_events:
                # The teaching example omits these. Supply two fixed test fields only for the state machine.
                if data!="[DONE]":
                    obj=json.loads(data)
                    assert "id" not in obj and "model" not in obj
                    data=json.dumps(dict(id="example",model="toy",**obj))
                state.accept(event,data)
            assert state.text=="先看一个例子。" and state.finish_reason=="stop" and state.usage["total_tokens"]==12
            assert state.status()==("completed_stop" if n==2 else "incomplete")
            rows.append(dict(ending=ending.decode(),count=n,bytes=len(wire),cuts=len(wire)+1,
                events=len(all_events),done=state.done,status=state.status(),wire_sha256=digest(wire)))
    return dict(client=digest(file.read_bytes()),archive=digest(archive.read_bytes()),rows=rows,
        cuts=sum(r["cuts"] for r in rows),single_byte_runs=len(rows),
        scope="Local parsing of shortened example. Add id and model only when testing ChatStream. No server or generated data.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    source=locate()
    proof=dict(commit=current.HEAD,driver=digest(Path(__file__).read_bytes()),
               inventory=digest((HERE/"reader-code-blocks.json").read_bytes()),
               text={k:digest(v.encode()) for k,v in source.items()},qwen=prefixes(source),sse=stream(source))
    (HERE/"code-review-protocol.json").write_bytes((json.dumps(proof,ensure_ascii=False,indent=2)+"\n").encode())
    print(proof["qwen"]["rows"][0]["lengths"],len(proof["qwen"]["rows"]),proof["sse"]["cuts"])
