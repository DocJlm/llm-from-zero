"""Measure the reader column in desktop screen pairs with different digests. Read only."""
from pathlib import Path
from collections import Counter
from PIL import Image
import sys
from part17_reader_zip import HERE,digest,read,write

def rows(path):
    with Image.open(path) as image:
        assert image.size==(1280,850)
        return {i:image.crop((380,i,979,i+1)).tobytes() for i in range(65,850)}


def compare(root):
    reports=[HERE/f"code-review-keyboard-{k}.json" for k in ("normal","pages")]
    results=[]
    for a,b in zip(*(read(f)["visits"] for f in reports),strict=True):
        assert all(a[k]==b[k] for k in a if k not in ("name","screenshot"))
        for r in (a,b):
            assert digest(root/r["name"])==r["screenshot"]
        if a["screenshot"]==b["screenshot"]:
            continue
        first,second=[rows(root/r["name"]) for r in (a,b)]
        hits=Counter()
        for dy in range(-150,151):
            hits[dy]=sum(v==second.get(y+dy) for y,v in first.items())
        dy,count=hits.most_common(1)[0]
        unmatched=[y for y in first if y+dy in second and second[y+dy]!=first[y]]
        results.append(dict(page=a["id"],offset=dy,same=count,overlap=len(first)-abs(dy),
                            unmatched=len(unmatched),first_differences=unmatched[:10]))
    return dict(inputs={p.name:digest(p) for p in reports},driver=digest(Path(__file__)),different=results,
                region_xyxy=[380,65,979,850],comparison="Rows in common, x unchanged, offset is pages y minus normal y.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=compare(Path(sys.argv[1]))
    write(HERE/"code-review-position.json",result)
    print(result["different"])
