"""Exercise the delivered reader package, including optional clean retrieval and deterministic training replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, read, write, digest

NAME = "answer-windows"
LAB = Path("labs/198-answer-windows")


def fetch(site):
    prefix = site.rstrip("/")+"/labs/"+NAME+"/"
    with urlopen(prefix+NAME+".zip",timeout=90) as stream:
        raw=stream.read()
    checksum=sha256(raw).hexdigest()
    with urlopen(prefix+"SHA256SUMS.txt",timeout=40) as stream:
        assert stream.read().decode().split() == [checksum, NAME+".zip"]
    return raw,checksum


def check(site, plain, work, extended):
    manifest=read(HERE/"answer-windows-models.json")
    raw,checksum=fetch(site)
    assert checksum==manifest["archive"]["sha256"]
    env={**os.environ,"CUDA_VISIBLE_DEVICES":"","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1",
         "HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","PYTHONDONTWRITEBYTECODE":"1","PYTHONUTF8":"1"}
    with TemporaryDirectory(prefix="reader-",dir=work) as tmp:
        root=Path(tmp)/NAME
        with ZipFile(BytesIO(raw)) as z:
            assert sorted(z.namelist())==sorted(NAME+"/"+k for k in manifest["archive"]["members"])
            for name,h in manifest["archive"]["members"].items():
                part=z.read(NAME+"/"+name);p=root/name
                assert p.resolve().is_relative_to(root.resolve()) and sha256(part).hexdigest()==h
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(part)
        def run(interpreter, args, timeout=180):
            p=subprocess.run([interpreter,"-B","-X","utf8",*args],cwd=root,env=env,capture_output=True,timeout=timeout)
            if p.returncode:
                raise RuntimeError(p.stderr.decode("utf8","replace")[-2400:])
            return p.stdout
        version=json.loads(run(plain,["-c","import json,sys,importlib.metadata as m;print(json.dumps([sys.version.split()[0],[v.metadata['Name'] for v in m.distributions()]]))"]))
        assert version[1]==[]
        geometry=[]
        for length,width,stride,start,stop in [(10,7,7,6,8),(10,7,5,6,8),(322,150,100,207,322),(322,150,75,207,322)]:
            args=[LAB/"span_windows.py","--length",str(length),"--width",str(width),"--stride",str(stride),"--start",str(start),"--stop",str(stop)]
            example=json.loads(run(plain,args))
            assert example["endpoint_demo"]["answer"]=="蓝舟"
            geometry.append(example["coverage"]["containing"])
        assert geometry==[[],[[5,10]],[[200,322]],[]]
        computed=json.loads(run(plain,[LAB/"check_cards.py","--json"]))
        assert computed==manifest["summary"]
        result=dict(site=site,archive_sha256=checksum,members=len(manifest["archive"]["members"]),
                    stdlib=version,interval_checks=computed["interval_checks"],cases=geometry,
                    heldout_requests=sum(v["requests"] for job in computed["runs"] for v in job["results"].values()))
        if extended:
            partitions=json.loads(run(sys.executable,[LAB/"check_batch_weights.py"]))
            assert partitions==read(root/"research/first-edition-review/answer-windows-partitions.json")
            result["cpu_partition_sizes"]=[r["sizes"] for r in partitions["partitions"]]
            def train(pair):
                layout,seed=pair
                src=root/"observed"/f"{layout}-{seed}";dest=root/f"repeat-{layout}-{seed}"
                run(sys.executable,[LAB/"train_cards.py","--layout",layout,"--seed",str(seed),"--out",dest],timeout=300)
                old,new=read(src/"run.json"),read(dest/"run.json")
                assert {k:v for k,v in old.items() if k not in ("train_seconds","files")} == {k:v for k,v in new.items() if k not in ("train_seconds","files")}
                for name in ("updates.json","move_record.jsonl","change_query.jsonl"):
                    assert (src/name).read_bytes()==(dest/name).read_bytes(),name
                import torch
                before=torch.load(src/"final.pt",weights_only=True,map_location="cpu")
                after=torch.load(dest/"final.pt",weights_only=True,map_location="cpu")
                assert before.keys()==after.keys() and all(torch.equal(before[k],after[k]) for k in before)
                return dict(layout=layout,seed=seed,equal_log_rows=old["updates"],equal_score_rows=1000,
                            checkpoint_tensor_values_equal=True,checkpoint_container_equal=digest(src/"final.pt")==digest(dest/"final.pt"))
            with ThreadPoolExecutor(max_workers=2) as pool:
                result["repeat_runs"]=list(pool.map(train,[(k,s) for s in (11,29,47) for k in ("center","rotate")]))
            assert not (root/".references").exists()
            script="research/reading/leedl-hw7-windows-20261212.py"
            first=run(sys.executable,[script,"--fetch","--replay"],timeout=480)
            second=run(sys.executable,[script,"--replay"],timeout=360)
            assert first==second
            result["upstream_replay"]=dict(first="clean, fetched hash-locked inputs",second="offline",
                input_files=sum(p.is_file() for p in (root/".references").rglob("*")),
                result_sha256=digest(root/"research/reading/leedl-hw7-windows-20261212.json"))
    return result


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site");parser.add_argument("plain",type=Path);parser.add_argument("work",type=Path)
    parser.add_argument("receipt",type=Path);parser.add_argument("--extended",action="store_true")
    args=parser.parse_args()
    result=check(args.site,args.plain.resolve(strict=True),args.work.resolve(strict=True),args.extended)
    write(args.receipt,result)
    print(result["archive_sha256"],result["heldout_requests"],result.get("upstream_replay",{}))
