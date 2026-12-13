"""Reconcile fixed teaching files with original text notes and supplemental visual reviews."""
from collections import Counter
from hashlib import sha1,sha256
import json
from pathlib import Path
import platform
import re

import fitz
import torch
from torch.nn.utils import prune


root=Path(__file__).resolve().parents[2]
notes=root/"research/reading"
m=root/"research/manifests"
audit=root/"research/reading-audit-20261108"
repo="datawhalechina/leedl-tutorial"
commit="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
here=Path(__file__).stem
supplements={
    0:"warmup-20261213",1:"hw1-20261213",2:"hw2-20261213",3:"hw3-20261213",4:"hw4-20261213",
    5:"hw5-split-20261213",6:"vision-20261213",7:"hw7-windows-20261212",8:"hw8-20261213",
    9:"hw9-20261213",10:"vision-20261213",11:"hw11-20261213",12:"hw12-20261213",
    13:"hw13-14-public-20261211",14:"hw13-14-public-20261211",15:"hw15-20261212",16:"figures-20261213"
}


def h(b):
    return sha256(b).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def reconcile():
    spec=read(m/"datawhalechina--leedl-tutorial.json")
    assert (spec["repository"],spec["commit"])==(repo,commit)
    locked={f["path"]:f for f in spec["files"]}
    assert len(locked)==len(spec["files"])==78
    marked={k for k,f in locked.items() if f["reading_state"]=="full_text_read"}
    assert marked=={k for k in locked if k.endswith((".ipynb",".pdf")) or k=="docs/errata.md"}
    old={}
    for part in ["foundations-006.jsonl","foundations-007.jsonl"]:
        for i,line in enumerate((notes/part).read_text("utf8").splitlines(),1):
            q=json.loads(line)
            if q["repository"]!=repo or q["commit"]!=commit:
                continue
            assert q["status"]=="full_text_read" and q["path"] not in old
            assert all(q[k] for k in ["knowledge_points","writing_observations","technical_caveats","read_scope"])
            old[q["path"]]=(part,i,q["read_scope"],h(line.encode()))
    assert marked==old.keys()
    assignments=read(audit/"leedl-homework.json")["assignments"]
    assert len(assignments)==15
    for j in assignments:
        for field in ("code","slide"):
            link=j[field]
            key=link["local_path"]
            assert link["local_commit"]==commit and link["local_blob"]==locked[key]["blob_sha"]
            assert old[key][:2]==(link["local_ledger"],link["line"])
    visuals=read(m/"leedl-figures-20261213.json")
    assert visuals["commit"]==commit
    pics=visuals["errata"]["images"]+visuals["homework"]["local"]
    assert len({row["path"] for row in pics})==len(pics)==25
    for item in pics:
        k=item["path"]
        assert item["git"]==locked[k]["blob_sha"]
        assert item["sha256"]==h((root/".references"/repo/k).read_bytes())
    inline=Counter(p["book"] for p in visuals["homework"]["retained_images"])
    detail=[]
    counts=Counter()
    for path in sorted(marked):
        source=(root/".references"/repo/path).read_bytes()
        part,line,scope,note_hash=old[path]
        assert locked[path]["reading_record"]==part and len(source)==locked[path]["bytes"]
        assert h(source)==locked[path]["sha256"]
        assert sha1(f"blob {len(source)}\0".encode()+source).hexdigest()==locked[path]["blob_sha"]
        match=re.search("/HW([0-9]+)_",path)
        number=int(match[1]) if match else 0 if "/Warmup/" in path else 16
        extra="leedl-"+supplements[number]+".md"
        entry=dict(path=path,blob=locked[path]["blob_sha"],sha256=h(source),ledger=part,line=line,
                   ledger_line_sha256=note_hash,earlier_scope=scope,related_notes=extra,
                   related_notes_sha256=h((notes/extra).read_bytes()))
        if path.endswith(".pdf"):
            doc=fitz.open(stream=source,filetype="pdf")
            assert int(re.search(r"\d+",scope)[0])==len(doc)
            counts["pdf"]+=1
            counts["pages"]+=len(doc)
            entry["pages"]=len(doc)
            if number in (5,7,13,14):
                entry["supplemental_view"]=here+".md"
                entry["page_rgb_sha256"]=[h(page.get_pixmap().samples) for page in doc]
                counts["pages_in_supplement"]+=len(doc)
        elif path.endswith(".ipynb"):
            nb=json.loads(source.decode("utf-8-sig"))["cells"]
            assert int(re.search(r"\d+",scope)[0])==len(nb)
            entry.update(cells=len(nb),retained_images=inline[path])
            counts["notebooks"]+=1
            counts["cells"]+=len(nb)
            counts["retained_images"]+=inline[path]
        else:
            counts["errata"]+=1
        detail.append(entry)
    assert counts==dict(pdf=18,pages=525,pages_in_supplement=142,notebooks=17,cells=645,retained_images=47,errata=1)
    residual=locked.keys()-marked-{p["path"] for p in pics}
    assert len(residual)==17
    return dict(original_rows=len(locked),original_full_text=len(marked),summary=counts,
                picture_locations=len(pics),picture_index_sha256=h((m/"leedl-figures-20261213.json").read_bytes()),
                outside_text_and_picture_sets=sorted(residual),files=detail)


def examples():
    # HW5. The return value is distinct from the state after clipping.
    p=torch.nn.Parameter(torch.zeros(2,dtype=torch.float64))
    p.grad=torch.tensor([3.,4.],dtype=torch.float64)
    before=torch.nn.utils.clip_grad_norm_([p],1.).item()
    after=p.grad.norm().item()
    assert before==5 and 0.99999<after<=1
    # HW7. Count how many valid spans a particular stride leaves split between windows.
    def miss(stride):
        return [i for i in range(62) if not any(t<=i and i+2<t+32 for t in range(0,64,stride))]
    assert miss(32)==[30,31] and miss(31)==[30,61] and not miss(30)
    # HW13. A mask adds a buffer; removing it restores the same dense layer dimensions.
    net=torch.nn.Linear(8,4,bias=False)
    with torch.no_grad():
        net.weight.copy_(torch.arange(1,33).reshape(4,8))
    prune.l1_unstructured(net,"weight",amount=0.5)
    x=torch.ones(1,8)
    masked=net(x).detach()
    assert net.weight_mask.numel()==32 and net.weight_orig.numel()==32
    assert net.weight.count_nonzero().item()==16
    prune.remove(net,"weight")
    assert torch.equal(masked,net(x)) and list(net.weight.shape)==[4,8]
    assert net.weight.count_nonzero().item()==16 and len(list(net.buffers()))==0
    # HW14. Only the tasks already encountered enter the denominator.
    scores=[[90],[90,50],[90,50,100]]
    averages=[sum(v)/len(v) for v in scores]
    assert averages==[90,70,80] and all(v[0]==90 for v in scores)
    return dict(clip_returned=before,actual_norm=after,uncovered_starts={s:miss(s) for s in (32,31,30)},
                weight_shape=list(net.weight.shape),remaining_nonzeros=16,masked_output=masked.tolist(),
                scores=scores,seen_task_mean=averages)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(1)
    data=dict(repository=repo,commit=commit,driver=h(Path(__file__).read_bytes()),python=platform.python_version(),
              pymupdf=fitz.VersionBind,torch=torch.__version__,evidence=reconcile(),cpu=examples(),
              scope="Existing full-text rows and linked visual supplements. No new full-text rows. No course run.")
    (m/(here+".json")).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf8",newline="\n")
    print(data["evidence"]["summary"],data["cpu"])
