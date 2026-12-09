"""Read the fixed table cells as decimal rationals. No synthesis, inference or audio inputs."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from statistics import mean,median
import re
from part17_reader_zip import ROOT,read,write,digest

BASE=ROOT/".references/minimax-speech-primary-v1"
MAN=ROOT/"research/minimax-speech-primary-v1/cache-file-index.json"
PINS={row["path"]:row for row in read(MAN)}
USED={}


def verified(name):
    f=BASE/name
    item=PINS[f.relative_to(ROOT).as_posix()]
    assert digest(f)==item["sha256"] and f.stat().st_size==item["bytes"]
    USED[name]=item["sha256"]
    return f


def page(i):
    return verified(f"paper/pages/{i:02d}.txt").read_text("utf8")


def table(i,n):
    rows={}
    for line in page(i).splitlines():
        m=re.fullmatch(r"([A-Za-z]+)\s+((?:\d+\.\d+\s+){3}\d+\.\d+)",line.strip())
        if m:
            name=m[1].lower()
            assert name not in rows
            rows[name]=tuple(map(Fraction,m[2].split()))
    assert len(rows)==n
    return rows


def info(x):
    return dict(exact=str(x),rounded_6=f"{float(x):.6f}")


def leave_out(deltas,k):
    samples={}
    for excluded in combinations(sorted(deltas),k):
        samples[excluded]=mean(d for key,d in deltas.items() if key not in excluded)
    return dict(omit=k,cases=len(samples),negative=sum(v<0 for v in samples.values()),
                minimum=info(min(samples.values())),maximum=info(max(samples.values())),
                max_at=[list(g) for g,v in samples.items() if v==max(samples.values())])


def audit():
    verified("paper/paper-v1.pdf")
    for i in (7,8,9,10,11):
        verified(f"paper/rendered/page-{i:02d}.png")
    assert "Speech-02-HD" in page(8) and "Speech-02-Turbo" in page(8)
    assert "50 unique sentences" in page(9) and "Whisper-large-v3" in page(9)
    assert "Paraformer-zh" in page(7)
    two,three=table(10,24),table(11,7)
    assert set(three)<set(two)
    assert two["arabic"][:2]==(Fraction("1.665"),Fraction("1.666"))
    assert three["romanian"][-1]==Fraction("0.69")
    assert two["vietnamese"][1]==Fraction("73.415") and two["thai"][1]==Fraction("73.936")
    langs=sorted(two)
    errors={name:a-b for name,(a,b,_,_) in two.items()}
    sim={name:c-d for name,(_,_,c,d) in two.items()}
    assert sum(x<0 for x in errors.values())==11 and min(sim.values())>0
    assert min(a-b for a,b,_,_ in three.values())<0 and all(a<b and c<d for a,b,c,d in three.values())
    assert mean(errors.values())==mean(r[0] for r in two.values())-mean(r[1] for r in two.values())
    assert median(errors.values())>0 and mean(errors.values())<0
    # Independently compare all equally weighted subsets of size 22 or 23.
    stability=[leave_out(errors,k) for k in (1,2)]
    for row in stability:
        alternate=[sum(group)/len(group) for group in combinations(errors.values(),24-row["omit"])]
        assert len(alternate)==row["cases"] and sum(x<0 for x in alternate)==row["negative"]
        assert info(max(alternate))==row["maximum"] and info(min(alternate))==row["minimum"]
    assert "cc-by-sa-4.0" in verified("dataset/README.md").read_text("utf8").lower()
    files=sorted((BASE/"dataset/text").glob("*.txt"))
    assert [p.stem for p in files]==langs
    uneven,duplicate={},{}
    for name in langs:
        lines=verified("dataset/text/"+name+".txt").read_text("utf8").splitlines()
        assert len(lines)==100
        pairs=[line.split("|",1) for line in lines]
        assert all(s in (name+"_male",name+"_female") and t for s,t in pairs)
        counts=Counter(s for s,t in pairs)
        if sorted(counts.values())!=[50,50]:
            uneven[name]=counts
        starts={}
        for i,(_,t) in enumerate(pairs,1):
            if t in starts:
                duplicate.setdefault(name,[]).append([starts[t],i])
            starts.setdefault(t,i)
    assert duplicate=={"portuguese":[[70,71]]} and uneven=={"cantonese":{"cantonese_female":62,"cantonese_male":38}}
    return dict(scope="2025 年 v1 表 2、3 的显示值。行均值、中位差及逐一、逐对留出是本书重算。未读音频，未重新测量模型或估计显著性。文件与表格不假定有逐条对应关系。",
                pins=USED,manifest_sha256=digest(MAN),dataset_revision=read(ROOT/"research/manifests/minimax-speech-primary-v1.json")["dataset_revision"],
                requests=dict(rows=2400,uneven=uneven,duplicates_by_exact_text=duplicate),
                table2=dict(direction="MiniMax minus ElevenLabs",n=24,wer_lower=11,wer_higher=13,sim_higher=24,
                            wer_means=[info(mean(r[j] for r in two.values())) for j in (0,1)],
                            mean_difference=info(mean(errors.values())),median_paired_difference=info(median(errors.values())),
                            leave_out=stability),
                table3=dict(direction="Zero-Shot minus One-Shot",n=7,wer_lower=7,sim_lower=7,
                            targets=sorted(three)))


if __name__=="__main__":
    assert __debug__
    result=audit()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["table2"],result["table3"])
