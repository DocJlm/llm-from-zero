"""Rebuild the prepublication dependency errata from the seven recorded baselines."""
import argparse
import ast
from copy import copy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

BASE = "41025d71fa8d9855a2d399de20a127cee2facfc2"
BEFORE = read(HERE/"numpy-cpu-comparison.json")["cases"]
PUBLIC = ROOT/"docs/public"
RECEIPT = HERE/"numpy-cpu-pack.json"


def hash_bytes(b):
    return sha256(b).hexdigest()


def original(p):
    return subprocess.check_output(["git","show",BASE+":"+p.relative_to(ROOT).as_posix()],cwd=ROOT)


def guide():
    module = ast.parse((HERE/"answer-window-pack.py").read_text("utf8"))
    node, = [stmt for stmt in module.body if isinstance(stmt,ast.Assign)
             and isinstance(stmt.targets[0],ast.Name) and stmt.targets[0].id=="GUIDE"]
    return ast.literal_eval(node.value).encode()


def changes(n,z,public,outputs):
    lab = ROOT/"labs"/("198-answer-windows" if n==198 else public.name)
    prefix = public.name+"/" if n in (140,141,149,198) else ""
    inside = {}
    if n==198:
        inside[prefix+"START.txt"] = guide()
        inside[prefix+"labs/"+lab.name+"/README.md"] = (lab/"README.md").read_bytes()
        return inside
    manifest = n in (139,140,141)
    mirrors = {"README.md":"README-v1.txt" if manifest else "README.md.txt"}
    if manifest:
        mirrors["requirements-cpu.txt"] = "requirements-cpu.txt"
    elif n==150:
        mirrors["requirements.txt"] = "requirements.txt"
    for name,target in mirrors.items():
        content = (lab/name).read_bytes()
        assert b"numpy" in content.lower()
        inside[prefix+name] = outputs[public/target] = content
    if manifest:
        key = prefix+"MANIFEST.json"
        m = json.loads(z.read(key))
        paths = [prefix+f["path"] for f in m["files"]]
        assert sorted(paths+[key]) == sorted(z.namelist())
        for record,path in zip(m["files"],paths,strict=True):
            prev = z.read(path)
            assert (len(prev),hash_bytes(prev)) == (record["bytes"],record["sha256"])
            if path in inside:
                record.update(bytes=len(inside[path]),sha256=hash_bytes(inside[path]))
        out = (json.dumps(m,ensure_ascii=False,indent=2)+"\n").replace("\n","\r\n").encode()
        inside[key] = outputs[lab/"MANIFEST.json"] = outputs[public/"MANIFEST-v1.json"] = out
    return inside


def sums(public,outputs):
    path = public/"SHA256SUMS.txt"
    lines = original(path).splitlines(keepends=True)
    result = []
    names = set()
    for line in lines:
        old,name = line.rstrip(b"\r\n").split(b"  ",1)
        item = public/name.decode()
        assert item.resolve().is_relative_to(public.resolve()) and item not in names
        names.add(item)
        data = outputs[item] if item in outputs else item.read_bytes()
        if item not in outputs:
            assert hash_bytes(data)==old.decode(),item
        result.append(hash_bytes(data).encode()+line[64:])
    assert names.issuperset(p for p in outputs if p.parent==public)
    outputs[path] = b"".join(result)
    return len(lines)


def build(n,row,outputs):
    target = PUBLIC/row["archive"]
    public = target.parent
    source = original(target)
    assert hash_bytes(source)==row["sha256"]
    result = dict(archive=row["archive"],before=row["sha256"])
    with ZipFile(BytesIO(source)) as z:
        names = z.namelist()
        assert len(names)==len(set(names)) and z.testzip() is None
        if n==122:
            assert target.read_bytes()==source and row["sha256"]=="4eb6e72f5b5588b44a5985e7f7fafc698d3d2fd3ebc05441e7dc342923e7aacc"
            return dict(result,sha256=row["sha256"],bytes=len(source),members=len(names),changed=[])
        inside = changes(n,z,public,outputs)
        buf = BytesIO()
        with ZipFile(buf,"w") as out:
            for info in z.infolist():
                name = info.filename
                content = inside[name] if name in inside else z.read(info)
                out.writestr(copy(info),content,compress_type=ZIP_DEFLATED,compresslevel=6 if n==198 else 9)
        rebuilt = buf.getvalue()
        with ZipFile(BytesIO(rebuilt)) as current:
            assert current.namelist()==names and current.testzip() is None
            changed = sorted(k for k in names if current.read(k)!=z.read(k))
            assert changed==sorted(inside)
            assert all(k.endswith(("README.md","/START.txt","MANIFEST.json","requirements-cpu.txt","requirements.txt"))
                       and current.read(k)==inside[k] for k in changed)
    outputs[target] = rebuilt
    result.update(sha256=hash_bytes(rebuilt),bytes=len(rebuilt),members=len(names),changed=changed)
    if n==150:
        p = public/"asset-map.json"
        raw = original(p)
        assert raw.count(row["sha256"].encode())==1
        outputs[p] = raw.replace(row["sha256"].encode(),result["sha256"].encode())
    result["public_checksums"] = sums(public,outputs)
    print(n,len(names),changed,result["sha256"],flush=True)
    return result


def main(apply):
    outputs = {}
    results = {k:build(int(k),v,outputs) for k,v in BEFORE.items()}
    for p,b in outputs.items():
        if p.read_bytes()!=b:
            assert apply and p.read_bytes()==original(p),p
    if apply:
        for p,b in outputs.items():
            if p.read_bytes()!=b:
                p.write_bytes(b)
    for p,b in outputs.items():
        assert digest(p)==hash_bytes(b),p
    report = dict(baseline=BASE,driver=digest(Path(__file__)),cases=results)
    if apply:
        write(RECEIPT,report)
    assert read(RECEIPT)==report
    print("verified",len(outputs),"files")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    main(parser.parse_args().write)
