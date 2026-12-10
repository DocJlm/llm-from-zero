"""Compare complete printed coordinates with PDF vector markers in the 16 Figure 14 panels."""
from hashlib import sha256
import json
from pathlib import Path
import re

import fitz
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

ROOT=Path(__file__).resolve().parents[2]
PDF=ROOT/".references/molmo-grounding/molmo-v2.pdf"


def inspect():
    with fitz.open(PDF) as doc:
        page=doc[21]
        placements=page.get_image_info()
        assert len(doc)==30 and len(placements)==25  # 16 photos in Figure 14, nine panels in Figure 15.
        boxes=placements[:16]
        points=[]
        for drawing in page.get_drawings():
            rgb=drawing.get("fill")
            if rgb and 0.84<rgb[0]<0.89 and 0.34<rgb[1]<0.39 and 0.58<rgb[2]<0.62:
                bounds=drawing["rect"]
                points.append((bounds.tl+bounds.br)/2)
        h=[84,158,231,300,368]
        text_left=[121,258,383,486]
        text_right=[186,309,412,546]
        rows=[]
        for ix,img in enumerate(boxes):
            row,col=divmod(ix,4)
            box=fitz.Rect(img["bbox"])
            clip=fitz.Rect(text_left[col],h[row],text_right[col],h[row+1])
            caption=page.get_textbox(clip)
            shown=[(float(x),float(y)) for _,x,y in re.findall(r'x(\d*)="([\d.]+)"\s+y\1="([\d.]+)"',caption)]
            centers=[(100*(pt.x-box.x0)/box.width,100*(pt.y-box.y0)/box.height)
                     for pt in points if box.contains(pt)]
            distances=[]
            if shown:
                errors=cdist(shown,centers)
                ii,jj=linear_sum_assignment(errors)
                distances=errors[ii,jj].tolist()
                assert len(ii)==len(shown)
            rows.append(dict(panel=ix+1,image_px=[img["width"],img["height"]],vector_markers=len(centers),
                             complete_printed_coordinates=len(shown),ellipsis="…" in caption,
                             none_text="There are none." in " ".join(caption.split()),
                             max_normalized_distance=max(distances,default=None)))
    assert [v["panel"] for v in rows if v["none_text"]]==[5,7,14]
    assert [v["panel"] for v in rows if v["complete_printed_coordinates"]<v["vector_markers"]]==[1,9,11,15]
    return dict(pdf_sha256=sha256(PDF.read_bytes()).hexdigest(),page=22,figure=14,panels=rows,
                scope="PDF markers and fully printed x/y pairs only. Locations use the PDF placement box and marker center. Not a recount of real objects or model outputs.")


if __name__=="__main__":
    assert __debug__
    report=inspect()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(sum(v["vector_markers"] for v in report["panels"]),sum(v["complete_printed_coordinates"] for v in report["panels"]),max(v["max_normalized_distance"] or 0 for v in report["panels"]))
