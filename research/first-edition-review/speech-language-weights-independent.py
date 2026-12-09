"""Direct arithmetic from visual inspection of pages 10 and 11, independent of text extraction."""
from itertools import combinations
from pathlib import Path
from part17_reader_zip import HERE, read, write, digest

# Paired differences in 0.001 units, manually calculated down the page in print order.
# MiniMax minus ElevenLabs. Do not reorder before checking the signs or direction.
t2_wer=[
    -13774,-175,-17402,-7127,-118,-1,-55,-1117,-200,-72535,-71235,
    821,178,546,340,1334,403,85,649,1531,1025,1767,1702,1135]
t2_sim=[
    103,143,108,38,76,30,147,93,120,374,212,183,69,94,58,119,85,83,73,110,93,111,76,88]
# Zero-shot minus one-shot. Romanian one-shot SIM is printed with two decimals.
t3_wer=[-2273,-2272,-3585,-1281,-1203,-992,-1129]
t3_sim=[-43,-65,-101,-19,-13,-59,-33]


def verify():
    # Verify every hand-entered delta against the fixed text after the independent entry.
    from importlib import import_module
    parser=import_module("speech-language-weights")
    for page,n,wer,sim in [(10,24,t2_wer,t2_sim),(11,7,t3_wer,t3_sim)]:
        parsed=parser.table(page,n)
        for (name,(w0,w1,s0,s1)),dw,ds in zip(parsed.items(),wer,sim,strict=True):
            assert 1000*(w0-w1)==dw and 1000*(s0-s1)==ds,(page,name,dw,ds)
    main=read(HERE/"speech-language-weights.json")
    a=main["table2"]
    b=main["table3"]
    def triple(k):
        return [sum(t2_wer)-sum(s) for s in combinations(t2_wer,k)]
    assert len(t2_wer)==len(t2_sim)==24 and len(t3_wer)==len(t3_sim)==7
    assert sum(x<0 for x in t2_wer)==a["wer_lower"]==11
    assert sum(x>0 for x in t2_sim)==a["sim_higher"]==24
    assert sum(x<0 for x in t3_sim)==b["sim_lower"]==7
    assert sum(x<0 for x in t3_wer)==b["wer_lower"]==7
    ordered=sorted(t2_wer)
    middle=ordered[11:13]
    assert sum(t2_wer)==-172223 and sum(middle)==263
    assert a["mean_difference"]["exact"]=="-172223/24000"
    assert a["median_paired_difference"]["exact"]=="263/2000"
    for row in a["leave_out"]:
        k=row["omit"]
        totals=triple(k)
        assert max(totals)<0 and len(totals)==row["negative"]==row["cases"]
        for field,number in [("minimum",min(totals)),("maximum",max(totals))]:
            assert f"{number/(1000*(24-k)):.6f}"==row[field]["rounded_6"]
    assert max(triple(2))==sum(t2_wer)-t2_wer[9]-t2_wer[10]
    return dict(scope="按 v1 第 10 和 11 页原图从上到下手工计算列差，以千分之一为单位。核对方向与删行端点，未重新测量。",
                input=digest(HERE/"speech-language-weights.json"),
                matched_pairs=62,paired_central_two=middle,wer_total=sum(t2_wer),thai_vietnamese_contribution=(t2_wer[9]+t2_wer[10])/24000,
                leave_two_max_total=max(triple(2)),leave_two_min_total=min(triple(2)),
                signs=[sum(d<0 for d in arr) for arr in [t2_wer,t2_sim,t3_wer,t3_sim]])


if __name__=="__main__":
    assert __debug__
    result=verify()
    print(result)
    write(Path(__file__).with_suffix(".json"),result)
