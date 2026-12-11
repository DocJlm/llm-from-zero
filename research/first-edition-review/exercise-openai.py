"""Check the supporting examples for three end-of-page questions. No weights or network."""
from collections import Counter
from fractions import Fraction
from itertools import combinations,product
from math import log,prod
from runpy import run_path

from part17_reader_zip import HERE,ROOT,digest,write


def clip():
    script=ROOT/"labs/114-multimodal-evidence/check_transcript.py"
    probe=run_path(str(script))
    b=probe["load"]()["B5"]
    sentence=b["transcript"]
    hits=probe["spans"](sentence,"6除以9")
    assert hits==[[23,27]]
    i,j=hits[0]
    assert sentence[j:j+2]=="0億" and sentence[i:j+2]=="6除以90億"
    return dict(query=sentence[i:j],range=hits[0],next_two=sentence[j:j+2],
                response=b["response_sha256"],probe=digest(script))


def allocation():
    # The same seven requests are correct for both branches in this first construction.
    questions="ABCDEFGHIJ"
    passed=set(questions[:7])
    def score(route):
        return len(passed-set(route)),len(passed&set(route))
    histogram=Counter(score(x) for x in combinations(questions,3))
    assert histogram=={(7,0):1,(6,1):21,(5,2):63,(4,3):35}
    assert score("ABC")== (4,3) and score("ABJ")== (5,2)
    # Now retain only the ten observed answers for ABJ. Treat the ten unseen answers as unknown.
    possibilities=Counter()
    for hidden in product((0,1),repeat=10):
        short=5+sum(hidden[:3])
        long=2+sum(hidden[3:])
        possibilities[short,long]+=1
    assert set(possibilities)==set(product(range(5,9),range(2,10)))
    return dict(subsets=sum(histogram.values()),
                observed=[dict(short=s,long=l,count=n) for (s,l),n in sorted(histogram.items())],
                after_swap=dict(long="ABJ",short="CDEFGHI",ways=sum(possibilities.values()),
                                distinct_full_score_pairs=len(possibilities),all_short=[5,8],all_long=[2,9]))


def metrics():
    # 100 independent binary predictions with one scored position each.
    pairs=[]
    for common,rare in [(.6,.75),(.7,.25)]:
        p=[common]*99+[rare]
        pairs.append(dict(frequent=common,rare=rare,nll=-sum(map(log,p))/len(p),
                          correct=sum(x>.5 for x in p)))
    assert pairs[1]["nll"]<pairs[0]["nll"] and [x["correct"] for x in pairs]==[100,99]
    rates=[(Fraction(1,4),Fraction(1)),(Fraction(1,2),Fraction(1,2))]
    assert prod(rates[0])==prod(rates[1])==Fraction(1,4)
    assert sum(rates[0])/2==Fraction(5,8) and sum(rates[1])/2==Fraction(1,2)
    return dict(binary_examples=pairs,
                pass_rates=[dict(rates=list(map(str,row)),product=str(prod(row)),
                                 arithmetic=str(sum(row)/2)) for row in rates])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=dict(clip=clip(),routing=allocation(),metrics=metrics())
    write(HERE/"exercise-openai.json",result)
    print(result)
