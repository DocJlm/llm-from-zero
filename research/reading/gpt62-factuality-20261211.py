"""Read pinned source snapshots and test constructed response/claim counts. No model calls."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from html.parser import HTMLParser
from itertools import combinations,product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
CACHE=HERE.parents[1]/".references/gpt62-20261211"
SITE="https://deploymentsafety.openai.com/"
PAGES={
    "work":("gpt-6-2-astra-sol","2026-11-17",119,[1,6,72,73]),
    "chat":("gpt-6-2-chatgpt","2026-11-23",30,[1,4,16,17])
}
PINS={
    "work.pdf":"6abf62b0831eb7541daed597d84ff296cc85663c6133614a1f42897da4307f50",
    "chat.pdf":"c220086c02fb803cb318e77c168792b82135646cdf63e15b3511340a6df3c63c",
    "work.html":"d157dd4c0c38dee46df72aa84c104240ec9e2eda32301498d9ac178ab5926648",
    "chat.html":"e69b27ea0f566b0f881f9a9271df770386e2c6f29115e85020a50dabaad8b045",
    "hub.html":"c18a5a83995889d1a2b4ee411a5992418ecb94a96438e06c84c35fc0c6f08350"
}


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


class Anchors(HTMLParser):
    def __init__(self,source):
        super().__init__()
        self.links=set()
        self.feed(source)
    def handle_starttag(self,name,attrs):
        if name=="a":
            self.links.add(dict(attrs).get("href"))


def record(file):
    raw=CACHE/file
    info=json.loads((CACHE/(file+".json")).read_bytes())
    assert digest(raw)==PINS[file]==info["sha256"] and raw.stat().st_size==info["size"]
    assert info["status"]==200 and info["url"]==info["final"]
    return info


def capture(folder):
    records={file:record(file) for file in PINS}
    index=Anchors((CACHE/"hub.html").read_text("utf8"))
    assert records["hub.html"]["url"]==SITE
    coverage={}
    for label,(slug,date,pages,selection) in PAGES.items():
        path=CACHE/(label+".pdf")
        assert "/"+slug in index.links
        assert records[label+".html"]["url"]==SITE+slug
        relative=slug+"/"+slug+".pdf"
        assert "/"+relative in Anchors((CACHE/(label+".html")).read_text("utf8")).links
        assert records[label+".pdf"]["url"]==SITE+relative
        text=folder/(label+".txt")
        subprocess.run(["pdftotext","-enc","UTF-8","-layout",path,text],check=True)
        lines=text.read_text("utf8").split("\f")
        assert len(lines)==pages+1 and date in lines[0]
        focus=" ".join(lines[selection[-2]-1].split())
        for key in (["229","771","1,000","separate grader"] if label=="work" else ["percentage of claims","at least one factual error"]):
            assert key in focus
        seen={}
        for number in selection:
            out=folder/f"{label}-{number}"
            scale=1000 if number<10 else 1350
            subprocess.run(["pdftoppm","-f",str(number),"-l",str(number),"-scale-to",str(scale),"-png","-singlefile",path,out],check=True)
            assert digest(out.with_suffix(".png"))==digest(CACHE/(out.name+".png"))
            seen[number]=dict(scale=scale,png=digest(out.with_suffix(".png")),
                              extracted=sha256(lines[number-1].encode()).hexdigest())
        coverage[label]=dict(date=date,total_pages=pages,physical_pages=seen)
    check=folder/"labels"
    subprocess.run(["pdftoppm","-f","17","-l","17","-scale-to","3300","-x","345","-y","265","-W","1738",
                    "-H","790","-png","-singlefile",CACHE/"chat.pdf",check],check=True)
    assert digest(check.with_suffix(".png"))==digest(CACHE/"labels.png")
    return dict(records=records,coverage=coverage,chart3_detail=digest(CACHE/"labels.png"),
                direct_announcement_download_status=403,work_card_selection_total=229+771)


# Manual transcription of two series in chat Figure 3. Tenths of one percentage point, not observed counts.
POINTS={
    "factuality_heavy":{"sol_oct07":[54,19],"chat_nov23":[63,12]},
    "user_flagged":{"sol_oct07":[135,35],"chat_nov23":[101,15]},
    "high_stakes":{"sol_oct07":[41,9],"chat_nov23":[49,9]},
}


def construct(response_rate,claim_rate,width):
    # Invent 1,000 equal-length answers per series. There is no link to the sample size on the other card.
    n=1000
    bad=response_rate
    errors=claim_rate*width
    if not bad<=errors<=bad*width:
        return None
    q,r=divmod(errors,bad)
    per_answer=[q+1]*r+[q]*(bad-r)+[0]*(n-bad)
    assert max(per_answer)<=width and min(per_answer)>=0
    assert F(sum(v>0 for v in per_answer),n)==F(response_rate,1000)
    assert F(sum(per_answer),n*width)==F(claim_rate,1000)
    return dict(width=width,answers=n,claims=n*width,wrong_claims=errors,affected=bad,
                histogram={str(k):v for k,v in sorted(Counter(per_answer).items())})


def arithmetic():
    deltas={name:[str(F(a-b,10)) for a,b in zip(pair["chat_nov23"],pair["sol_oct07"],strict=True)]
            for name,pair in POINTS.items()}
    pool={}
    for name,values in POINTS["factuality_heavy"].items():
        pool[name]={w:construct(*values,w) for w in range(1,21)}
    choices=[(a,b) for a,b in product(range(1,21),repeat=2) if pool["sol_oct07"][a] and pool["chat_nov23"][b]]
    directions=Counter("longer" if b>a else "same" if b==a else "shorter" for a,b in choices)
    assert len(choices)==270 and all(directions.values()) and len(directions)==3
    examples=[dict(sol=pool["sol_oct07"][a],chat=pool["chat_nov23"][b]) for a,b in ((6,6),(6,10),(10,6))]
    # An independent eight-answer example for two different judges, neither nested by definition.
    sets=range(8)
    matrix=Counter()
    for general in combinations(sets,3):
        for repeated in combinations(sets,2):
            common=len(set(general)&set(repeated))
            matrix[str(common)]+=1
    assert sum(matrix.values())==1568 and matrix==dict(zip(("0","1","2"),(560,840,168)))
    # Table 12. Applying the stated linear rule to the displayed means is not exact inversion.
    def adjust(raw,length):
        return F(raw)-F(147,100)*F(length-2000,500)
    rounded={}
    for model,raw,length,printed,witness in [
        ("sol_oct07","62.2",4360,"55.2","62.18"),
        ("chat_nov23","67.3",5035,"58.4","67.30")]:
        adjusted=adjust(raw,length)
        value=adjust(witness,length)
        assert abs(F(witness)-F(raw))<F(1,20) and abs(value-F(printed))<F(1,20)
        rounded[model]=dict(raw=raw,length=length,printed=printed,using_displayed=float(adjusted),
                            hypothetical_raw=witness,hypothetical_adjusted=float(value))
    return dict(transcribed_tenths_of_pp=POINTS,pp_delta_chat_minus_sol=deltas,
                constructed_pairs=len(choices),chat_width_relative_to_sol=dict(directions),
                hypothetical_answers=examples,two_judges_overlap=dict(matrix),rounding_example=rounded)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    target=Path(__file__).with_suffix(".json")
    data=arithmetic()
    if sys.argv[1:]==["--counts"]:
        saved=json.loads(target.read_bytes())
        assert saved["arithmetic"]==data and saved["checker"]==digest(Path(__file__))
    elif not sys.argv[1:]:
        with TemporaryDirectory() as tmp:
            result=dict(checker=digest(Path(__file__)),arithmetic=data,source=capture(Path(tmp)))
        target.write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    else:
        raise ValueError("Use --counts for a source-free arithmetic check")
    print(data["chat_width_relative_to_sol"],data["two_judges_overlap"],data["rounding_example"])
