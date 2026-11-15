"""Run fixed Lab106 CPU synthesis trials; retain phoneme plans, integer durations and PCM identities."""
import argparse
import hashlib
import importlib.metadata as md
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import wave

from part16_voice_assets import prepare

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/"labs/106-speech-generation"
sys.path.insert(0,str(LAB))
from frontend_plan import plan_phonemes


def read(path):return json.loads(path.read_bytes())


def save(path,data):
    raw=(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode()
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_bytes(raw)
    temp.replace(path)


def sha(data):return hashlib.sha256(data).hexdigest()


def deny_network(event,args):
    if event in {"socket.connect","socket.getaddrinfo"}:
        raise RuntimeError("Offline worker attempted a network request")


def build(assets,threads):
    begin=time.perf_counter()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",TOKENIZERS_PARALLELISM="false")
    sys.addaudithook(deny_network)
    spec=prepare(assets)
    verified=time.perf_counter()
    import torch
    import numpy as np
    import spacy
    import espeakng_loader
    from misaki import en,zh,espeak
    from kokoro import KModel
    torch.set_num_threads(threads)
    torch.manual_seed(1610)
    imported=time.perf_counter()
    sources={}
    for package,record in spec["code"].items():
        dist=md.distribution(package)
        for name,expected in record["verified_git_blobs"].items():
            path=Path(dist.locate_file(name))
            if not path.is_file():continue
            raw=path.read_bytes()
            assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==expected,name
            sources[name]=sha(raw)
    assert {"misaki/en.py","misaki/zh.py","misaki/espeak.py","misaki/data/us_gold.json",
            "misaki/data/us_silver.json","kokoro/model.py","kokoro/istftnet.py"}<=sources.keys()
    assert md.version("en_core_web_sm")=="3.8.0" and spacy.util.is_package("en_core_web_sm")
    lib=Path(espeakng_loader.get_library_path())
    native_data=Path(espeakng_loader.get_data_path())
    assert lib.is_file() and native_data.is_dir()
    data_path=Path(os.environ.get("LAB106_ESPEAK_DATA",native_data))
    tree={}
    for path in sorted(native_data.rglob("*")):
        if path.is_file():
            rel=path.relative_to(native_data)
            raw=path.read_bytes()
            if native_data!=data_path:assert (data_path/rel).read_bytes()==raw,rel
            tree[rel.as_posix()]=sha(raw)
    assert set(tree)=={p.relative_to(data_path).as_posix() for p in data_path.rglob("*") if p.is_file()}
    os.environ["ESPEAK_DATA_PATH"]=str(data_path)
    espeak.EspeakWrapper.set_data_path(str(data_path))
    spacy.require_cpu()
    fallback=espeak.EspeakFallback(british=False)
    eng=en.G2P(trf=False,british=False,fallback=fallback)
    assert eng.fallback is fallback
    chinese=zh.ZHG2P(version="1.1",en_callable=lambda text:eng(text)[0])
    frontend_ready=time.perf_counter()
    model=KModel(repo_id=spec["repo"],config=str(assets/"config.json"),model=str(assets/"kokoro-v1_1-zh.pth")).float().eval()
    # Verify the native loader, including the identity affine terms added for ONNX export.
    weights=torch.load(assets/"kokoro-v1_1-zh.pth",map_location="cpu",weights_only=True,mmap=True)
    assert set(weights)==set(dict(model.named_children()))
    identity_terms=[]
    for key,state in weights.items():
        if all(k.startswith("module.") for k in state):state={k[7:]:v for k,v in state.items()}
        component=getattr(model,key)
        loaded=component.load_state_dict(state,strict=False)
        assert not loaded.unexpected_keys,loaded
        for missing in loaded.missing_keys:
            parent,name=missing.rsplit(".",1)
            layer=component.get_submodule(parent)
            assert isinstance(layer,torch.nn.InstanceNorm1d) and layer.affine and name in {"weight","bias"},missing
            param=getattr(layer,name)
            assert torch.equal(param,torch.full_like(param,1 if name=="weight" else 0)),missing
            identity_terms.append(key+"."+missing)
    voices={v:torch.load(assets/"voices"/(v+".pt"),map_location="cpu",weights_only=True) for v in ("af_maple","zf_001")}
    assert all(p.device.type=="cpu" for p in model.parameters())
    details=dict(verified_seconds=verified-begin,import_seconds=imported-verified,
                 frontend_init_seconds=frontend_ready-imported,model_and_voices_load_seconds=time.perf_counter()-frontend_ready,
                 python=platform.python_version(),platform=platform.platform(),torch=torch.__version__,
                 numpy=np.__version__,dtype="float32",offline=True,model=spec["repo"],revision=spec["revision"],
                 parameters=sum(p.numel() for p in model.parameters()),component_keys=list(weights),identity_affine_terms=identity_terms,
                 context=model.context_length,voice_shapes={v:list(t.shape) for v,t in voices.items()},source_sha256=sources,
                 espeak_library_sha256=sha(lib.read_bytes()),espeak_data_files=len(tree),
                 espeak_data_tree_sha256=sha(json.dumps(tree,sort_keys=True).encode()),espeak_data_mirrored=native_data!=data_path,
                 packages={d.metadata["Name"]:d.version for d in md.distributions() if d.metadata["Name"]})
    return eng,chinese,model,voices,details


def generate(runtime,item,speed,out,trial_id,seed,keep_wave):
    import torch
    import numpy as np
    eng,chinese,model,voices,_=runtime
    torch.manual_seed(seed)
    started=time.perf_counter()
    voice="af_maple" if item["language"]=="en" else "zf_001"
    phones,_=(eng if voice=="af_maple" else chinese)(item["text"])
    issues=[]
    if "❓" in phones:issues.append("G2P returned an unknown marker")
    if "🧪" in item["text"]:issues.append("No accepted spoken expansion was registered for the source symbol 🧪")
    bank=voices[voice]
    plan=plan_phonemes(dict(text=item["text"],phonemes=phones,vocab=model.vocab,max_phones=min(510,model.context_length-2),
                            voice_rows=len(bank),frontend_issues=issues))
    front=time.perf_counter()
    result=dict(id=trial_id,material=item["id"],speed=speed,seed=seed,voice=voice,plan=plan,
                frontend_seconds=front-started,status=plan["status"],first_chunk_ready_seconds=None,chunks=[])
    if plan["status"]!="ready_for_model":return result
    audio=[]
    with torch.inference_mode():
        for chunk in plan["chunks"]:
            ids=torch.tensor([chunk["token_ids"]],dtype=torch.long)
            start=time.perf_counter()
            wave_tensor,dur=model.forward_with_tokens(ids,bank[chunk["voice_row"]],speed)
            values=wave_tensor.detach().reshape(-1).cpu().numpy().copy()
            ready=time.perf_counter()
            assert np.isfinite(values).all() and values.size>0
            durations=dur.reshape(-1).tolist()
            assert len(durations)==ids.numel() and min(durations)>=1
            if not audio:
                result["first_chunk_ready_seconds"]=ready-started
                result["_first_chunk_at"]=ready
            result["chunks"].append(dict(samples=len(values),duration_units=durations,model_seconds=ready-start,
                                         float32_sha256=sha(values.tobytes())))
            audio.append(values)
    joined=np.concatenate(audio)
    pcm=np.clip(np.rint(joined.astype(np.float64)*32768),-32768,32767).astype("<i2")
    buf=io.BytesIO()
    with wave.open(buf,"wb") as f:
        f.setparams((1,2,24000,0,"NONE","not compressed"));f.writeframes(pcm.tobytes())
    wav=buf.getvalue();pcm_ready=time.perf_counter()
    result.update(status="generated",samples=len(pcm),seconds=len(pcm)/24000,
                  pcm_ready_seconds=pcm_ready-started,model_seconds=sum(c["model_seconds"] for c in result["chunks"]),
                  peak=float(np.max(np.abs(joined))),clipped_samples=int(np.count_nonzero((joined>=1)|(joined< -1))),
                  pcm_sha256=sha(pcm.tobytes()),wav_sha256=sha(wav),wave_saved=keep_wave)
    if keep_wave:
        folder=out/"waves";folder.mkdir(exist_ok=True)
        path=folder/(result["wav_sha256"]+".wav")
        if not path.exists():path.write_bytes(wav)
    result["write_seconds"]=time.perf_counter()-pcm_ready
    return result


def worker(args):
    start=time.perf_counter()
    plans=read(LAB/"d-plan-v1.json")["trials"]
    trials=[x for x in plans if x["id"] in set(args.ids)]
    assert [x["id"] for x in trials]==args.ids and trials
    materials={x["id"]:x for x in read(LAB/"d-materials-v1.json")["texts"]}
    threads=trials[0]["condition"]["threads"]
    runtime=build(args.assets,threads)
    import torch
    info=runtime[-1];warmups=[];last=None
    save(args.out/(trials[0]["id"]+"-env.json"),info)
    for trial in trials:
        c=trial["condition"];threads=c["threads"]
        if last!=threads and c["phase"]=="warm":
            torch.set_num_threads(threads)
            for mid in ("T01","E01"):
                r=generate(runtime,materials[mid],1.0,args.out,"warmup-"+mid,1610,False)
                assert r["status"]=="generated",r
                warmups.append(dict(before=trial["id"],threads=threads,material=mid,samples=r["samples"]))
        last=threads
        mid=trial["material_ids"][0]
        try:
            r=generate(runtime,materials[mid],c["speed"],args.out,trial["id"],1610,True)
        except Exception as exc:
            r=dict(id=trial["id"],material=mid,status="error",error_type=type(exc).__name__,error=str(exc))
        r["condition"]=c
        first=r.pop("_first_chunk_at",None)
        if c["phase"]=="cold_process" and first is not None:
            r["process_to_first_chunk_seconds"]=first-args.parent_start
        save(args.out/(trial["id"]+".json"),r)
        print(trial["id"],r["status"],r.get("samples"),flush=True)
    save(args.out/(trials[0]["id"]+"-session.json"),dict(warmups=warmups,worker_wall_seconds=time.perf_counter()-start))


def main(args):
    if args.ids:
        worker(args)
        return
    plans=[r for r in read(LAB/"d-plan-v1.json")["trials"] if r["experiment"] in ("D02","D03")]
    if args.demo:
        plans=[r for r in plans if r["experiment"]=="D03" and r["condition"]["repetition"]==1 and r["material_ids"][0] in ("E05","T09","T10")]
    args.out.mkdir(parents=True,exist_ok=False)
    save(args.out/"run-plan.json",dict(ids=[r["id"] for r in plans],seed=1610,source_plan_sha256=sha((LAB/"d-plan-v1.json").read_bytes()),
         clock="perf_counter; process-cold, OS file cache uncontrolled. First chunk is ready in memory, not audible playback.",
         sample_rate=24000,assembly="concatenate complete model chunks with zero added pause or fades",demo=args.demo))
    cold=[[r] for r in plans if r["condition"]["phase"]=="cold_process"]
    warm=[r for r in plans if r["condition"]["phase"]=="warm"]
    with tempfile.TemporaryDirectory(prefix="lab106-espeak-") as temp:
        env=dict(os.environ)
        native=Path(md.distribution("espeakng-loader").locate_file("espeakng_loader/espeak-ng-data"))
        if os.name=="nt" and not str(native).isascii() and "LAB106_ESPEAK_DATA" not in env:
            mirror=Path(temp)/"espeak-ng-data"
            shutil.copytree(native,mirror)
            env["LAB106_ESPEAK_DATA"]=str(mirror)
        for group in cold+([warm] if warm else []):
            cmd=[sys.executable,"-X","utf8","-B",str(Path(__file__).resolve()),"--assets",str(args.assets),"--out",str(args.out),
                 "--ids",*[r["id"] for r in group],"--parent-start",str(time.perf_counter())]
            subprocess.run(cmd,check=True,env=env)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--assets",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--demo",action="store_true")
    p.add_argument("--ids",nargs="+",help=argparse.SUPPRESS)
    p.add_argument("--parent-start",type=float,default=0,help=argparse.SUPPRESS)
    main(p.parse_args())
