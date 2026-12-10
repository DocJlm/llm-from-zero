"""Identify the published vision tables, count questions per image, and recheck two examples against their CSVs."""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha1, sha256
import json
from pathlib import Path

from bs4 import BeautifulSoup
from PIL import Image

HERE = Path(__file__).resolve().parent
REF = HERE.parents[1]/".references/claude-vision-history"
REV = "044eabfc306abfe9340c5741f0093aefc5973d06"


def digest(name):
    return sha256((REF/name).read_bytes()).hexdigest()


def source_rows():
    originals = {}
    for month,slug in [("march","claude-3-family"),("june","claude-3-5-sonnet")]:
        doc = BeautifulSoup((REF/(month+".html")).read_bytes(),"html.parser")
        if month=="march":
            heading=next(h for h in doc.select("h2,h3,strong") if h.get_text(strip=True)=="Strong vision capabilities")
            fig=heading.find_next("img")
        else:
            fig=doc.find("img",alt="Claude 3.5 Sonnet vision evals")
        image=month+"-vision.img"
        with Image.open(REF/image) as im:
            originals[month]=dict(page="https://www.anthropic.com/news/"+slug,html_sha256=digest(month+".html"),
                                  figure=fig["src"],figure_bytes=(REF/image).stat().st_size,
                                  figure_sha256=digest(image),pixels=list(im.size))
    return originals


def verify():
    sources=source_rows()
    counts,records,population={},{},{}
    for split,blob in [("human","47a59641f43136c0a67d27aff4cde564c6a511ae"),("augmented","3dae5842ea264d60461c0d1f4633b2ca339a65ae")]:
        name=f"test_{split}.json"
        raw=(REF/name).read_bytes()
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
        records[split]=json.loads(raw)
        counts[split]=Counter(row["imgname"] for row in records[split])
        population[split]=dict(rows=len(records[split]),images=len(counts[split]),git_blob=blob,
                               sha256=digest(name),multiplicity=dict(sorted(Counter(counts[split].values()).items())))
    union=counts["human"].keys()|counts["augmented"].keys()
    overlap=counts["human"].keys()&counts["augmented"].keys()
    assert [len(union),len(overlap)]==[1509,103]
    food,stores="41699051005347","multi_col_803"
    def rows(name):
        with (REF/(name+".csv")).open(encoding="utf8",newline="") as f: return list(csv.reader(f))
    first,*data=rows(food)
    assert first[0]=="Country"
    by_food={r[0]:Decimal(r[1]) for r in data}
    diff=by_food["Lamb"]-by_food["Corn"]
    labels=[r["label"] for r in records["human"] if r["imgname"]==food+".png"]
    assert labels==[str(len(by_food)),str(diff)]
    headers,*data=rows(stores)
    west=headers.index("Western Europe")
    north=headers.index("North America")
    year,= (r for r in data if r[0]=="2020")
    assert year[west]==year[north]=="47"
    sample=records["augmented"][0]
    assert sample["imgname"]==stores+".png" and sample["label"]==year[west]
    examples={}
    for name in (food,stores):
        with Image.open(REF/(name+".png")) as image:
            examples[name]=dict(pixels=list(image.size),png_sha256=digest(name+".png"),csv_sha256=digest(name+".csv"))
    return dict(release_pages=sources,chartqa_commit=REV,population=population,unique_filenames=len(union),
                shared_filenames=len(overlap),examples=examples,food_categories=len(by_food),difference=str(diff),
                western_europe=int(year[west]),north_america=int(year[north]),repo_license_sha256=digest("LICENSE"),
                table_reading="Visual inspection of March and June vision tables. No Claude predictions in question files.")


if __name__=="__main__":
    result=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["population"],result["unique_filenames"],result["shared_filenames"],result["difference"])
