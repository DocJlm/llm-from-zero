"""Exercise the reader's commands in a clean directory and locate the drawn bars independently."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageColor

from part17_reader_zip import HERE, ROOT, digest, read, write


def run(directory, *args, ok=True):
    task=subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=directory,capture_output=True,timeout=90)
    if ok:
        if task.returncode:
            raise RuntimeError(task.stderr.decode("utf8","replace"))
    else:
        assert task.returncode != 0
    return task.stdout


def verify(archive_path):
    manifest=read(HERE/"shelf-chart-bundle.json")
    assert digest(archive_path)==manifest["sha256"]
    with TemporaryDirectory() as temp, ZipFile(archive_path) as archive:
        root=Path(temp).resolve()
        names=archive.namelist()
        assert set(names)=={"shelf-chart/"+k for k in manifest["members"]}
        assert len(set(names))==len(names) and archive.testzip() is None
        for n in names:
            assert (root/n).resolve().is_relative_to(root)
        archive.extractall(root)
        for n,signature in manifest["members"].items():
            assert digest(root/"shelf-chart"/n)==signature
        lab=root/"shelf-chart/labs/192-chart-evidence"
        design=read(lab/"design.json")
        reference=read(lab/"results.json")
        assert json.loads(run(lab,"read_chart.py"))==reference["totals"]
        one=json.loads(run(lab,"read_chart.py","--show","same_am-first_blue-am.png"))
        assert one==reference["rows"][0]
        run(lab,"make_charts.py","fresh-charts")
        run(lab,"read_chart.py","--charts","fresh-charts","--save","new.json")
        assert (lab/"new.json").read_bytes()==(lab/"results.json").read_bytes()
        run(lab,"read_chart.py","--save","new.json",ok=False)
        run(lab,"make_charts.py","fresh-charts",ok=False)
        run(lab,"read_chart.py","--show","unknown",ok=False)
        groups={r:Counter() for r in design["reader_rules"]}
        edits=[]
        for row in reference["rows"]:
            path=lab/"fresh-charts"/row["file"]
            assert digest(path)==row["sha256"]
            colors=design["palettes"][row["palette"]]
            boxes={}
            with Image.open(path) as img:
                # Identify all pixels of each legend color over the entire B group.
                region=img.crop((0,108,img.width,176))
                for shift,color in colors.items():
                    rgb=ImageColor.getrgb(color)
                    xy=[(x,y+108) for y in range(region.height) for x in range(region.width) if region.getpixel((x,y))==rgb]
                    xs,ys=zip(*xy)
                    box=(min(xs),min(ys),max(xs)+1,max(ys)+1)
                    assert len(xy)==(box[2]-box[0])*(box[3]-box[1])
                    boxes[shift]=box
                if row["edit"]!="same":
                    baseline=lab/"charts"/row["file"].replace(row["edit"]+"_","same_",1)
                    with Image.open(baseline) as old:
                        difference=ImageChops.difference(img,old).getbbox()
                    shift="PM" if row["edit"].startswith("target") else "AM"
                    assert difference and boxes[shift][1]<=difference[1]<difference[3]<=boxes[shift][3]
                    edits.append(dict(file=row["file"],changed_bbox=list(difference),shift=shift))
            target=boxes["PM"]
            assert list(target)==row["box"] and target[2]-target[0]==10*row["target"]
            upper=min(boxes.values(),key=lambda box:box[1])
            for key,box in [("follow_pm",target),("follow_am",boxes["AM"]),("upper_bar",upper)]:
                answer=row["answers"][key]
                x,y=answer["point"]
                value=Fraction(box[2]-box[0],10)
                assert value==answer["value"] and x==box[2]-1 and y==(box[1]+box[3])//2
                exact=value==row["target"]
                located=target[0]<=x<target[2] and target[1]<=y<target[3]
                facts=dict(exact=exact,located=located,both=exact and located,
                           within_five_percent=abs(value/row["target"]-1)<=Fraction(1,20))
                assert all(answer[k] is v for k,v in facts.items())
                groups[key].update(facts)
        assert groups==reference["totals"] and len(edits)==16
        return dict(archive_sha256=manifest["sha256"],members=len(names),images=reference["images"],
                    answers=sum(len(row["answers"]) for row in reference["rows"]),totals=groups,
                    reproduced_report=digest(lab/"new.json"),changed_bboxes=edits,independent_region="whole B group, both colors",
                    checker=digest(Path(__file__)))


if __name__=="__main__":
    assert __debug__
    path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"docs/public/labs/shelf-chart/shelf-chart.zip"
    result=verify(path)
    write(HERE/"shelf-chart-replay.json",result)
    print(result["images"],result["answers"],len(result["changed_bboxes"]),result["reproduced_report"])
