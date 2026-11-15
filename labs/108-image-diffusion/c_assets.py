"""Check the two pinned Lab108 C source assets and build the exact-pixel split without training."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import struct
import tarfile
from tempfile import TemporaryDirectory

LAB = Path(__file__).resolve().parent
WEIGHTS_SHA = "1558dbe3fb093b0857d473e376b711eeda1b186c557be5e85b3a56300cd49f0f"
CIFAR_MD5 = "c32a1d4ab5d03f1284b67883e8d87530"
BATCHES = [f"data_batch_{i}.bin" for i in range(1, 6)] + ["test_batch.bin"]
CLASSES = "airplane automobile bird cat deer dog frog horse ship truck".split()


def write(path, data):
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())


def digest(path, alg="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, alg).hexdigest()


def weights(path):
    if path.stat().st_size != 143020084 or digest(path) != WEIGHTS_SHA:
        raise ValueError("Weight bytes differ from the pinned Hub revision")
    structure = json.loads((LAB/"results/c-library-first-v1/model-structure.json").read_bytes())
    expected = {p["name"]: p["shape"] for p in structure["parameters"]}
    attention = {p["name"] for p in structure["attentions"]}
    migrated = {"query":"to_q", "key":"to_k", "value":"to_v", "proj_attn":"to_out.0"}
    rows = []
    with path.open("rb") as stream:
        size = struct.unpack("<Q", stream.read(8))[0]
        header = json.loads(stream.read(size))
        header.pop("__metadata__", None)
        position = 0
        for name, item in sorted(header.items(), key=lambda pair: pair[1]["data_offsets"][0]):
            parent, _, leaf = name.rpartition(".")
            prefix, _, role = parent.rpartition(".")
            mapped = f"{prefix}.{migrated[role]}.{leaf}" if prefix in attention and role in migrated else name
            left, right = item["data_offsets"]
            assert item["dtype"] == "F32" and expected.pop(mapped) == item["shape"]
            assert left == position and right-left == 4*math.prod(item["shape"])
            values = stream.read(right-left)
            assert len(values) == right-left
            rows.append(dict(source=name, target=mapped, shape=item["shape"], dtype="F32",
                             data_offsets=[left,right], sha256=hashlib.sha256(values).hexdigest()))
            position = right
        assert not expected and not stream.read(1)
    return dict(revision="267b167dc01f0e4e61923ea244e8b988f84deb80", sha256=WEIGHTS_SHA,
                bytes=path.stat().st_size, tensors=len(rows), renamed=sum(r["source"]!=r["target"] for r in rows),
                parameters=position//4, headers_and_payloads=rows)


def dataset(path, dest):
    if digest(path,"md5") != CIFAR_MD5:
        raise ValueError("CIFAR-10 binary archive differs from the authors' published MD5")
    folder = "cifar-10-batches-bin/"
    allowed = set(BATCHES) | {"batches.meta.txt","readme.html"}
    batches = {}
    inventory = {}
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if member.isdir() and member.name.rstrip("/") == folder.rstrip("/"):
                continue
            if not member.name.startswith(folder) or not member.isfile():
                raise ValueError("Unexpected member: "+member.name)
            name = member.name[len(folder):]
            if name not in allowed or name in inventory:
                raise ValueError("Unexpected or repeated file: "+name)
            data = archive.extractfile(member).read()
            inventory[name] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            if name == "batches.meta.txt":
                assert data.decode("ascii").rstrip("\r\n").splitlines() == CLASSES
            if name not in BATCHES:
                continue
            assert len(data)==30730000
            rows=[]
            for i in range(10000):
                start=i*3073
                label=data[start]
                assert label<10
                sha=hashlib.sha256(data[start+1:start+3073]).hexdigest()
                rows.append(dict(id=f"{name}:{i:05d}",label=label,pixel_sha256=sha))
            batches[name]=rows
    assert set(batches)==set(BATCHES) and "batches.meta.txt" in inventory
    train=[r for name in BATCHES[:-1] for r in batches[name]]
    test=batches[BATCHES[-1]]
    assert Counter(r["label"] for r in train)=={i:5000 for i in range(10)}
    assert Counter(r["label"] for r in test)=={i:1000 for i in range(10)}
    by_test=defaultdict(list)
    by_train=defaultdict(list)
    for r in test:
        r["split"]="test"
        by_test[r["pixel_sha256"]].append(r)
    for r in train:
        by_train[r["pixel_sha256"]].append(r)
    for sha, group in by_train.items():
        if sha in by_test:
            for r in group:
                r.update(split="excluded_test_overlap",representative=by_test[sha][0]["id"])
            continue
        fingerprint=hashlib.sha256(("Lab108-C-split-v1/"+sha).encode()).digest()
        group[0]["split"]="dev" if int.from_bytes(fingerprint,"big")%10==0 else "train"
        for r in group[1:]:
            r.update(split="excluded_train_duplicate",representative=group[0]["id"])
    rows=train+test
    counts=Counter(r["split"] for r in rows)
    sets={s:{r["pixel_sha256"] for r in rows if r["split"]==s} for s in ("train","dev","test")}
    assert all(sets.values()) and all(not (sets[a]&sets[b]) for a,b in (("train","dev"),("dev","test"),("train","test")))
    for split in sets:
        ids=sorted(r["id"] for r in rows if r["split"]==split)
        (dest/(split+"-ids.txt")).write_bytes(("\n".join(ids)+"\n").encode())
    with (dest/"rows.jsonl.gz").open("wb") as raw, gzip.GzipFile(filename="",fileobj=raw,mode="wb",mtime=0) as stream:
        for r in rows:
            stream.write((json.dumps(r,separators=(",",":"))+"\n").encode())
    conflicts={}
    for sha in by_train.keys() | by_test.keys():
        labels={r["label"] for r in by_train.get(sha,[])+by_test.get(sha,[])}
        if len(labels)>1:conflicts[sha]=sorted(labels)
    return dict(source="https://cave.cs.toronto.edu/kriz/cifar-10-binary.tar.gz", md5=CIFAR_MD5, sha256=digest(path),
                bytes=path.stat().st_size, members=inventory, official_train=len(train), official_test=len(test),
                classes=CLASSES,counts=counts, test_duplicate_groups=sum(len(g)>1 for g in by_test.values()),
                train_duplicate_groups=sum(len(g)>1 for g in by_train.values()),label_conflicts=dict(sorted(conflicts.items())),
                row_index_base=0, rows_sha256=digest(dest/"rows.jsonl.gz"),
                split_ids_sha256={s:digest(dest/(s+"-ids.txt")) for s in sets})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weights",type=Path,required=True)
    p.add_argument("--cifar",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.out.exists():p.error("Choose a new output directory")
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        dest=Path(tmp)/"verified"
        dest.mkdir()
        w=weights(args.weights)
        d=dataset(args.cifar,dest)
        write(dest/"weights.json",w)
        write(dest/"dataset.json",d)
        dest.rename(args.out)
    print(w["tensors"], w["renamed"], w["parameters"], d["counts"])
