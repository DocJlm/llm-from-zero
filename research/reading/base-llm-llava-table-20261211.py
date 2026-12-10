"""Match the two forms of the LLaVA table cited by the fixed Chinese tutorial."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from hashlib import sha1,sha256
import json
from pathlib import Path
import re

import pymupdf

ROOT=Path(__file__).resolve().parents[2]
TUTORIAL=ROOT/".references/datawhalechina/base-llm/docs/chapter20/01_blip2_llava.md"
IMAGE=ROOT/".references/base-llm-llava-20261211/20_1_5.png"
PAPER=ROOT/".references/multimodal-llava/primary-v1/paper-neurips2023.pdf"


def area(box):
    return max(0,box[2]-box[0])*max(0,box[3]-box[1])


def check():
    with pymupdf.open(PAPER) as pdf:
        short,ablation,full=(" ".join(pdf[i-1].get_text().split()) for i in (3,9,23))
    assert short.count("<omitted>")==4 and "<omitted>" not in full
    first="Context type 2: Boxes"
    last="Response type 1: conversation"
    chunk=full.split(first,1)[1].split(last,1)[0]
    boxes=[(name,tuple(Fraction(x.strip()) for x in coords.split(","))) for name,coords in
           re.findall(r"(person|backpack|suitcase|bicycle|car):\s*\[([0-9., ]+)\]",chunk)]
    counts=dict(Counter(n for n,b in boxes))
    assert counts=={"person":3,"backpack":2,"suitcase":2,"bicycle":1,"car":4}
    backpack=[b for n,b in boxes if n=="backpack"][1]
    suitcase=[b for n,b in boxes if n=="suitcase"][0]
    overlap=area([max(backpack[0],suitcase[0]),max(backpack[1],suitcase[1]),
                  min(backpack[2],suitcase[2]),min(backpack[3],suitcase[3])])
    iou=overlap/(area(backpack)+area(suitcase)-overlap)
    rounds=full.split(last,1)[1].split("Response type 2:",1)[0]
    assert rounds.count("Question:")==rounds.count("Answer:")==3
    assert "89.96%" in ablation and "0.96% lower than the feature before the last" in ablation
    assert "90.92" in ablation and Decimal("90.92")-Decimal("89.96")==Decimal("0.96")
    raw=IMAGE.read_bytes()
    return dict(tutorial_commit="b46efecd456cde9b3b0a572d289996dd106a1425",
                markdown_sha256=sha256(TUTORIAL.read_bytes()).hexdigest(),
                figure_git_blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),
                figure_sha256=sha256(raw).hexdigest(),figure_bytes=len(raw),paper_sha256=sha256(PAPER.read_bytes()).hexdigest(),
                pages=dict(tutorial=547,short=3,full=23,ablation=9),short_omissions=4,full_boxes=counts,
                conversation_pairs=3,backpack2_suitcase1_iou=str(iou),iou_decimal=float(iou),
                scienceqa_table8=dict(before_last=90.92,last=89.96,percentage_points=0.96))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    row=check()
    print(row["full_boxes"],row["backpack2_suitcase1_iou"],row["iou_decimal"])
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(row,indent=2)+"\n").encode())
