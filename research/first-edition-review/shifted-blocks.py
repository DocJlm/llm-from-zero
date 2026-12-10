"""Verify Lab21's window counts against the original padded document labels and visibility mask."""
import json
from pathlib import Path
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,write

LAB=ROOT/"labs/21-language-objectives"
def check(lab=LAB):
    lab=Path(lab).resolve(strict=True)
    sys.path.insert(0,str(lab))
    import shifted_blocks
    from language_objectives import packed_batch, padded_batch
    assert Path(shifted_blocks.__file__).resolve().parent == lab
    split_batch=shifted_blocks.split_batch
    docs=json.loads((lab/"corpus.json").read_bytes())
    packed=packed_batch(docs)
    seq=packed["documents"]
    flat=[v for doc in seq for v in doc]
    reference={}
    start=0
    for doc in seq:
        for offset in range(len(doc)-1):
            pos=start+offset
            reference[pos]=(flat[pos+1],list(range(start,pos+1)))
        start+=len(doc)
    assert len(reference)==int(padded_batch(docs)["loss_valid"].sum())
    cases=0
    for width in range(1,len(flat)+2):
        for lookback in (0,1,2,7,len(flat)):
            for keep in (False,True):
                r=split_batch(packed,width,lookback,keep)
                covered=len(flat)-1 if keep else ((len(flat)-1)//width)*width
                expect={p:v for p,v in reference.items() if p<covered}
                seen=[]
                for b in r["blocks"]:
                    assert b["input_ids"]==flat[b["context_start"]:b["stop"]]
                    for s in b["scored"]:
                        p=s["input_position"]; seen.append(p)
                        target,context=expect[p]
                        assert s["target"]==target and s["target_position"]==p+1
                        visible=[i for i in context if i>=max(0,(p//width)*width-lookback)]
                        assert s["visible"]==visible and s["missing_same_document"]==len(context)-len(visible)
                assert seen==list(expect) and len(expect)==r["counted_targets"]
                cases+=1
    examples=[]
    for flags in ([],["--keep-tail"],["--lookback","2","--keep-tail"],["--width","5"]):
        raw=subprocess.check_output([sys.executable,"-B","-X","utf8","shifted_blocks.py",*flags],cwd=lab)
        r=json.loads(raw)
        examples.append(dict(flags=flags,result=r))
    print(cases,[(x["result"]["counted_targets"],x["result"]["incomplete_context_targets"]) for x in examples])
    return dict(script=digest(lab/"shifted_blocks.py"),corpus=digest(lab/"corpus.json"),documents=seq,
                grid_cases=cases,examples=examples)


if __name__=="__main__":
    write(HERE/"shifted-blocks.json",check())
