"""Read two bars from PNG pixels and score each rule's numeric answer and evidence point."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
RULES = ("follow_pm", "upper_bar", "follow_am")


def read_image(image):
    """Known canvas layout and scale, with only RGB pixels supplying colors and lengths."""
    if image.size != (356,204):
        raise ValueError("Expected the original 356 by 204 canvas")
    am,pm = image.getpixel((129,19)), image.getpixel((220,19))
    bars = []
    for y in (126,150):
        color = image.getpixel((60,y))
        if color not in (am,pm):
            raise ValueError("Bar color absent from the legend")
        x = 60
        while x < image.width and image.getpixel((x,y)) == color:
            x += 1
        length = x-60
        if length == 0 or length % 10:
            raise ValueError("Bar length is not a positive whole number of units")
        bars.append((color, dict(value=length//10,point=[x-1,y])))
    if am == pm or bars[0][0] == bars[1][0]:
        raise ValueError("Expected two distinct shifts")
    by_color = dict(bars)
    return dict(follow_pm=by_color[pm], upper_bar=bars[0][1], follow_am=by_color[am])


def score(answer, value, box):
    x,y = answer["point"]
    left,top,right,bottom = box
    exact = answer["value"] == value
    relative = 20*abs(answer["value"]-value) <= value
    located = left <= x < right and top <= y < bottom
    return dict(exact=exact, within_five_percent=relative, located=located, both=exact and located)


def evaluate(folder):
    design = json.loads((HERE/"design.json").read_bytes())
    rows = []
    for edit,(am_change,pm_change) in design["edits"].items():
        value = design["base"]["B"]["PM"]+pm_change
        for order_name, order in design["orders"].items():
            center = 126+24*order.index("PM")
            box = [60,center-7,60+10*value,center+8]
            for palette in design["palettes"]:
                name = f"{edit}_{order_name}_{palette}.png"
                file = folder/name
                with Image.open(file) as im:
                    answers = read_image(im.convert("RGB"))
                rows.append(dict(file=name,sha256=sha256(file.read_bytes()).hexdigest(),
                            edit=edit,order=order_name,palette=palette,target=value,box=box,
                            answers={r:dict(**a, **score(a,value,box)) for r,a in answers.items()}))
    totals = {r:{metric:sum(row["answers"][r][metric] for row in rows)
                 for metric in ("exact","within_five_percent","located","both")} for r in RULES}
    return dict(images=len(rows),totals=totals,rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--charts",type=Path,default=HERE/"charts")
    parser.add_argument("--show",help="one filename from the charts directory")
    parser.add_argument("--save",type=Path,help="new JSON report")
    args=parser.parse_args()
    result=evaluate(args.charts)
    if args.show:
        matched=[row for row in result["rows"] if row["file"]==args.show]
        if not matched: parser.error("unknown chart")
        print(json.dumps(matched[0],indent=2))
    else:
        print(json.dumps(result["totals"],indent=2))
    if args.save:
        with args.save.open("x",encoding="utf8",newline="\n") as output:
            json.dump(result,output,ensure_ascii=False,indent=2)
            output.write("\n")
