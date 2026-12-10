"""Verify the inspected public snapshots, the four-answer exercise, and the original reader ZIP."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from bs4 import BeautifulSoup
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF = ROOT / ".references/openai-reasoning-history"
PAPER = ROOT / "docs/zh-cn/papers/o1-learning-to-reason.md"
ZIP = ROOT / "docs/public/labs/card-ballots/card-ballots.zip"
WEB = {
    "learn-o1.html": ("learning-to-reason-with-llms", "2024-09-12", "65fc0985ee8026c54cddcae7638208d106be96f36a7e6ec2b158cc776609177b"),
    "pro.html": ("introducing-chatgpt-pro", "2024-12-05", "57cacf65d95de30e25f481fb1a051071fa83f97ef46d53bf19ab9e71a243f7da"),
    "o3.html": ("introducing-o3-and-o4-mini", "2025-04-16", "08089b1aafda0f8cf3a579400be881fc8e2da4b7cac0686588d5c10f0ed888f1"),
}
FIGURES = {
    "compute.png": ("learn-o1.html", "compute.png", "d7b4b823ccde91b6be7849c921f06c5a5a093b97995ac3f5b6a2ac1a01fb3654"),
    "september.png": ("learn-o1.html", "headline-desktop.png", "6a9abd0c15a6a6304a8484b93a8e6af4098bf9347963e33e94ab38c771330988"),
    "o3-april.png": ("o3.html", "o3-o4_AIME2025.png", "c47d4c2dc97717c8205ba130d878c716d37a785b3eefb432a72f0eef0f114365"),
    "o4-mini-april.png": ("o3.html", "o3-o4_mini_AIME2025.png", "8ad3a29161af8bcbb3ac252f9cc373e5e2347f7872839093d0032d4f25898193"),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sources():
    docs, rows = {}, []
    for name,(slug,date,expected) in WEB.items():
        path = REF/name
        assert digest(path) == expected
        docs[name] = BeautifulSoup(path.read_bytes(),"html.parser")
        rows.append(dict(name=name, url=f"https://openai.com/index/{slug}/", published=date,
                         bytes=path.stat().st_size, sha256=expected))
    for name,(host,basename,expected) in FIGURES.items():
        path = REF/name
        urls = {im.get("src","").split("?")[0] for im in docs[host].select("main img")}
        url, = [u for u in urls if u.endswith("/"+basename)]
        assert digest(path)==expected
        with Image.open(path) as im:
            im.load()
            dimensions=list(im.size)
        rows.append(dict(name=name, url=url, bytes=path.stat().st_size, sha256=expected, dimensions=dimensions))
    def paragraphs(name):
        return [" ".join(p.stripped_strings) for p in docs[name].select("main p")]
    assert any(all(term in p for term in ("11.1/15","12.5/15","13.9/15","1000 samples")) for p in paragraphs("learn-o1.html"))
    assert any("99.5% pass@1" in p and "100% consensus@8" in p and "Python" in p for p in paragraphs("o3.html"))
    assert any("98.4% pass@1" in p and "100% consensus@8" in p for p in paragraphs("o3.html"))
    pro = docs["pro.html"]
    labels = []
    for heading in pro.select("main h5"):
        if "Competition Math (AIME 2024)" in heading.get_text(" ",strip=True):
            chart=heading
            while chart.find("svg") is None:
                chart=chart.parent
            labels.append([t.get_text(strip=True) for t in chart.select("svg text")])
    assert labels == [["50","78","86","pass@1 accuracy"],["37","67","80","4/4 reliability"]]
    chunks=[]
    for tag in pro.select("script"):
        value=tag.get_text()
        if "self.__next_f.push(" in value:
            chunk,_=json.JSONDecoder().raw_decode(value.split("self.__next_f.push(",1)[1])
            if len(chunk)>1 and isinstance(chunk[1],str):
                chunks.append(chunk[1])
    data="".join(chunks)
    chart_values = []
    for values in labels:
        matches=[]
        for text in data.split('"chartData":')[1:]:
            bars,end=json.JSONDecoder().raw_decode(text)
            if [round(b["value"]) for b in bars] == list(map(int,values[:3])) and values[3] in text[end:end+120]:
                matches.append(bars)
        bars, = matches
        assert [b["name"] for b in bars] == ["o1-preview","o1","o1 pro mode"]
        chart_values.append({b["name"]:b["value"] for b in bars})
    return rows, labels, chart_values


def score_sheet():
    counts=Counter()
    for passed in combinations(range(16),8):
        by_item=Counter(i//4 for i in passed)
        counts[len(by_item),sum(n==4 for n in by_item.values())]+=1
    assert sum(counts.values())==comb(16,8)==12870 and counts[2,2]==6
    return [dict(covered=c,all_four=p,arrangements=n) for (c,p),n in sorted(counts.items())]


def reader(archive):
    assert digest(archive)=="36d51fee3059638fdc515b1bae7e97a7676461d4faac98e8fc50d5e91fa753d4"
    source=PAPER.read_text(encoding="utf8")
    example,=re.findall(r"^~~~python\n(.*?)^~~~",source,re.S|re.M)
    with TemporaryDirectory() as tmp,ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(tmp)
        folder=Path(tmp)/"card-ballots"
        code=folder/"four_answers.py"
        code.write_bytes(example.encode())
        def run(name):
            return subprocess.check_output([sys.executable,"-B","-S","-X","utf8",name],cwd=folder).decode().strip()
        output=run(code.name)
        assert output=="30 22 14 0"
        checks=run("check.py")
        cards=json.loads((folder/"cards.json").read_bytes())
        original=digest(folder/"cards.json")
        records=[]
        for card in cards:
            gold=card["printed_label"]
            choices=card["ordered_labels"]
            tally=Counter()
            for omitted in range(5):
                kept=choices[:omitted]+choices[omitted+1:]
                frequencies=Counter(v for v in kept if v is not None)
                top=max(frequencies.values(),default=0)
                winner=next((v for v in kept if v is not None and frequencies[v]==top),None)
                tally["coverage"]+=gold in kept
                tally["selected"]+=winner==gold
                tally["perfect"]+=kept.count(gold)==4
            records.append(dict(card=card["card"],**tally))
        assert [sum(r[k] for r in records) for k in ("coverage","selected","perfect")]==[22,14,0]
    return dict(archive=digest(archive),cards=original,per_card=records,subset_count=30,
                listing=output,existing_checks=checks,printed_example_sha256=sha256(example.encode()).hexdigest())


if __name__ == "__main__":
    rows,labels,chart_values=sources()
    result=dict(originals=rows,december_aime_svg=labels,december_aime_chart_data=chart_values,
                board_with_eight_marks=score_sheet(),
                lab=reader(Path(sys.argv[1]) if len(sys.argv)>1 else ZIP), actual_model_calls=0)
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(labels,result["lab"]["listing"],result["board_with_eight_marks"])
