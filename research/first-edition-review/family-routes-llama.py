"""Check only the indicated LLaMA v1 excerpts and reproduce the mask shapes on CPU."""
from pathlib import Path
from hashlib import sha256
from itertools import combinations
from decimal import Decimal
from collections import Counter
import json
import torch

ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/".references/llama-family"
COMMIT="57b0eb62de0636e75af471e49e2f1862d908d9d8"


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def reference(start,count):
    # Independent condition. Each absolute query sees keys up to its own position.
    width=start+count
    return [[int(j<=start+i) for j in range(width)] for i in range(count)]


def check_shape(start,count):
    scores=torch.zeros(1,1,count,start+count)
    square=None
    if count>1:
        square=torch.triu(torch.full((1,1,count,count),-torch.inf),diagonal=start+1)
    allowed=reference(start,count)
    row=dict(start=start,count=count,score_shape=list(scores.shape),
             mask_shape=None if square is None else list(square.shape),expected=allowed)
    try:
        combined=scores if square is None else scores+square
    except RuntimeError as e:
        assert start>0 and count>1 and "size of tensor" in str(e)
        row["shape_error"]=str(e)
    else:
        assert (start==0 or count==1) and torch.isfinite(combined)[0,0].int().tolist()==allowed
        row["shape_error"]=None
    # Build a full causal matrix and take the exact suffix rows.
    full=torch.triu(torch.full((start+count,start+count),-torch.inf),diagonal=1)
    fixed=scores+full[start:]
    assert torch.isfinite(fixed)[0,0].int().tolist()==allowed
    row["rectangular_match"]=True
    return row


def check():
    torch.set_num_threads(1)
    src=CACHE/"repos/llama"/COMMIT/"llama/model.py"
    paper=CACHE/"papers/llama-1-v1"
    pdf=paper/"source.pdf"
    page=paper/"page-006.txt"
    assert digest(src)=="e4e4d56781f9967663b1af3f96c695605bc4d449b3854e25387228a31a77312c"
    assert digest(pdf)=="2e663675ae36ad12adb2f5a05281bac2747ecf8d23d92bedd9f937a89fee7136"
    lines=src.read_text("utf8").splitlines()
    for n,string in [(135,"start_pos + seqlen"),(143,"scores + mask"),(161,"int(2 * hidden_dim / 3)"),
                     (162,"// multiple_of"),(230,"seqlen > 1"),(231,"(1, 1, seqlen, seqlen)"),
                     (232,"diagonal=start_pos + 1"),(237,"h[:, -1, :]")]:
        assert string in lines[n-1],(n,lines[n-1])
    table=page.read_text("utf8").splitlines()
    assert "k = 100 for GSM8k (Minerva 540B" in table[17] and "k = 40 for GSM8k" in table[18]
    a,b=[list(map(Decimal,table[i].split()[-2:])) for i in [7,13]]
    assert a==[Decimal("52.4"),Decimal("68.5")] and b==[Decimal("50.9"),Decimal("69.7")]
    difference=[str(y-x) for x,y in zip(a,b)]
    assert difference==["-1.5","1.2"]
    cards=ROOT/"labs/180-card-ballots/cards.json"
    card=json.loads(cards.read_bytes())[0]
    labels=card["ordered_labels"]
    assert card["card"]=="山岬" and card["printed_label"]=="圆" and labels[:3]==["方","方","圆"]
    ballots=[]
    for group in combinations(range(5),3):
        seen=[labels[i] for i in group if labels[i] is not None]
        answer=Counter(seen).most_common(1)[0][0]
        ballots.append(dict(slots=[i+1 for i in group],covered="圆" in seen,voted=answer,correct=answer=="圆"))
    assert len(ballots)==10 and sum(r["covered"] for r in ballots)==6 and not ballots[0]["correct"]
    probes=[check_shape(n,k) for n in range(5) for k in range(1,5)]
    assert sum(bool(r["shape_error"]) for r in probes)==12
    return dict(scope="固定代码指定行的静态对照与 CPU 零张量形状测试，未导入上游实现或模型。表 7 节选和原创五张签分别计算。",
                commit=COMMIT,source=digest(src),pdf=digest(pdf),p6=digest(page),cards=digest(cards),
                torch=torch.__version__,probes=probes,llama65b_minus_minerva62b_points=difference,
                gsm8k_samples=dict(llama65b=100,minerva62b=100,minerva540b=40),ballots=ballots)


if __name__=="__main__":
    assert __debug__
    result=check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["probes"][13],result["llama65b_minus_minerva62b_points"],result["ballots"][0])
