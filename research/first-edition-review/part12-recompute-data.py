"""Rebuild Lab66/68 storage sets from slot metadata, never from addresses across runs."""
from collections import defaultdict
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, digest, read, write

BASE="51bbc925240b0de7bc78da83962c459085e0bac1"
PACK=read(HERE/"part12-bundle.json")
DOCS=ROOT/"docs/zh-cn/course/12-training-systems"
A=DOCS/"training-memory-lifecycle.md"
B=DOCS/"activation-recompute.md"
REPORTS=["labs/66-training-execution/results/reference-v1/observed.json",
         "labs/68-activation-recompute/results/reference-v1/report.json"]
TABLE=ROOT/"docs/.vitepress/theme/data/training-storage.json"


def code(path):
    return re.findall(r"^```python\n(.*?)^```",path.read_text("utf8"),re.M|re.S)


def examples(archive):
    assert digest(archive)==PACK["sha256"]
    first,second=code(A),code(B)
    assert (len(first),len(second))==(2,3)
    reverse=second[2].replace("size(packed - named)","size(named - packed)")
    assert reverse!=second[2]
    results=[]
    with TemporaryDirectory(prefix="重算 核对 ") as tmp,ZipFile(archive) as z:
        assert z.testzip() is None
        assert z.namelist()==["training-systems/"+name for name in sorted(PACK["members"])]
        z.extractall(tmp)
        folder=Path(tmp)/"training-systems"
        for name,sha in PACK["members"].items():
            assert digest(folder/name)==sha
        for name,s in [("read66",first[1]),("read68",second[1]),("check_union",second[2]),("reverse",reverse)]:
            script=folder/(name+".py")
            with script.open("xb") as f:
                f.write(s.encode())
            test=subprocess.run([sys.executable,"-B","-S","-X","utf8",script.name],
                                cwd=folder,capture_output=True,check=True,timeout=30)
            assert not test.stderr
            results.append(dict(script=name,sha256=digest(script),stdout=test.stdout.decode().splitlines()))
    assert len(results[0]["stdout"])==11 and sum(s.endswith(" True") for s in results[1]["stdout"])==8
    lines=results[2]["stdout"]
    assert "\n".join(lines) in B.read_text("utf8")
    assert results[3]["stdout"]==[lines[0].replace("18568","2696"),lines[1].replace("1128","15496")]
    return results


def identity(row):
    assert prod(row["shape"])==row["numel"]
    size={"torch.int64":8,"torch.float64":8,"torch.bool":1,"torch.float32":4}[row["dtype"]]
    assert row["numel"]*size==row["logical_bytes"]
    if "storage_nbytes" in row:
        key=row["device"],row["storage_data_ptr"],row["storage_nbytes"]
    else:
        key=row["device"],int(row["storage_address_in_this_process"],16),row["storage_bytes"]
    assert key[0]=="cpu" and ((key[1]>0 and key[2]>0) or key[1]==key[2]==row["numel"]==0)
    return key


def structure(rows):
    return {k:tuple(json.dumps(row[field]) for field in
                    ["shape","stride","dtype","device","storage_offset","logical_bytes"])+(identity(row)[2],)
            for k,row in rows.items()}


def groups(rows):
    result=defaultdict(list)
    for name,row in rows.items():
        key=identity(row)
        if key[2]:
            result[key].append(name)
    return dict(result)


def capacity(keys):
    return sum(k[2] for k in keys)


def summary(named,slots):
    a,b=groups(named),groups(slots)
    overlap=capacity(a.keys() & b.keys())
    total=capacity(a.keys() | b.keys())
    assert total==capacity(a)+capacity(b)-overlap
    return dict(named=capacity(a),packed=capacity(b),both=overlap,union=total,
                only_packed=total-capacity(a),only_named=total-capacity(b),
                repeats=[dict(slots=v,capacity=k[2]) for k,v in b.items() if len(v)>1])


def read66(snapshot):
    owned={r["name"].replace(":",".").replace("inputs","ids"):r["tensor"] for r in snapshot["known_owned_tensors"]}
    slots={int(r["name"].split(":")[1]):r["tensor"] for r in snapshot["packed_wrappers_reachable"]}
    stats=summary(owned,slots)
    for key,field in [("named","known_owned"),("packed","packed_reachable"),("union","known_plus_packed")]:
        assert stats[key]==snapshot[field+"_storages"]["unique_storage_bytes_at_this_checkpoint"]
    return owned,slots,stats


def read68(arm):
    s=arm["observation"]["at_F"]
    named={r["name"]:r for r in s["named_objects"]}
    slots={r["slot"]:r for r in s["reachable_slots"]}
    assert len(named)==len(s["named_objects"])==37 and not s["dead_slots"]
    assert len(slots)==s["reachable_slot_count"]==s["historical_slot_count"]
    assert sum(r["logical_bytes"] for r in slots.values())==s["reachable_logical_bytes"]
    assert [i for i,r in slots.items() if not identity(r)[2]]==s["empty_storage_slots"]
    a,b=groups(named),groups(slots)
    assert len(b)==len(s["storage_groups"]) and capacity(b)==s["reachable_storage_bytes"]
    recorded={(g["device"],g["storage_data_ptr"],g["storage_nbytes"]):g for g in s["storage_groups"]}
    assert recorded.keys()==b.keys()
    for k,indices in b.items():
        assert recorded[k]["slots"]==indices and recorded[k]["also_named_by"]==sorted(a.get(k,[]))
    stats=summary(named,slots)
    blocks={k for k,v in a.items() if any(name.startswith("parameter.blocks.") for name in v)}
    stats.update(block_overlap=capacity(blocks & b.keys()),other_overlap=capacity((a.keys()-blocks)&b.keys()),
                 shared_blocks=len(blocks & b.keys()),empty=s["empty_storage_slots"])
    return named,slots,stats


def verify():
    hashes={}
    for doc,name in zip([A,B],REPORTS):
        raw=(ROOT/name).read_bytes()
        assert raw==subprocess.check_output(["git","show",BASE+":"+name],cwd=ROOT)
        assert "/blob/"+BASE+"/"+name in doc.read_text("utf8")
        hashes[name]=sha256(raw).hexdigest()
        assert PACK["members"][name]==hashes[name]
    six,eight=[read(ROOT/f) for f in REPORTS]
    assert six["complete"] and eight["complete"] and all(c["passed"] for c in eight["checks"])
    stages=[]
    for snap in six["phase_snapshots"]:
        _,_,stats=read66(snap)
        stages.append(dict(update=snap["update"],phase=snap["phase"],categories=snap["category_logical_bytes"],
                           entries=snap["optimizer_state_entries"],owned=stats["named"],packed=stats["packed"],union=stats["union"]))
    assert stages==read(TABLE) and len(stages)==11
    owned,slots,six_stats=read66(six["phase_snapshots"][1])
    assert (stages[1]["update"],stages[1]["phase"])==(1,"forward_and_loss")
    (ordinary,os,one),(checkpoint,cs,two)=[read68(eight["arms"][name]) for name in ("ordinary","checkpoint")]
    assert structure(ordinary)==structure(checkpoint)
    assert ordinary.keys()-owned.keys()=={"block_output","boundary_input"}
    assert structure(owned).items()<=structure(ordinary).items()
    assert structure(os)==structure(slots) and len(os)==63
    assert six_stats["repeats"]==one["repeats"]==[dict(slots=v,capacity=n) for v,n in [([12,14],512),([37,39],512),([59,60],448)]]
    assert [os[i]["shape"] for i in (12,14)]==[[2,2,4,4],[4,4,4]]
    for i,name,n in [(3,"boundary_input",512),(53,"block_output",512),(8,"parameter.blocks.0.attention.qkv.weight",1536)]:
        assert identity(os[i])==identity(ordinary[name]) and identity(os[i])[2]==n
    assert identity(checkpoint["parameter.blocks.0.attention.qkv.weight"]) not in groups(cs)
    assert one["empty"]==[] and two["empty"]==[2] and len(cs)==15
    assert (one["shared_blocks"],two["shared_blocks"])==(16,0)
    assert (one["block_overlap"],two["block_overlap"])==(12800,0)
    assert one["other_overlap"]==two["other_overlap"]==1728
    assert six_stats["union"]==one["union"]==35792 and two["union"]==18352
    assert six_stats["both"]==13504 and six_stats["named"]==16200
    assert one["packed"]-two["packed"]==30240 and one["union"]-two["union"]==17440
    results=examples(ROOT/PACK["archive"])
    for output,stats in zip(results[2]["stdout"],[one,two],strict=True):
        assert list(map(int,output.split()[1:]))==[stats[k] for k in ("named","packed","both","only_packed","union")]
    return dict(python=sys.version.split()[0],runner=digest(Path(__file__)),reports=hashes,
                documents={f.name:digest(f) for f in (A,B,TABLE)},archive=PACK["sha256"],
                six=six_stats,ordinary=one,checkpoint=two,stages=stages,examples=results,
                scope="同路同点分组，跨报告仅比形状、类型、步幅、容量与槽号关系。读者 ZIP 运行三段标准库代码及反向练习，无新增模型调用。")


if __name__=="__main__":
    assert __debug__
    result=verify()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["six"],result["ordinary"],result["checkpoint"])
