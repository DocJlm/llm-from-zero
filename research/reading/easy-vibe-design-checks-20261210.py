"""Recount the declared, opaque sRGB colors in the fixed design exercises."""
from importlib import import_module
import json
import re

pm = import_module("easy-vibe-stage3-controls-20261210")
locales = ["zh-cn","ar-sa","de-de","en","es-es","fr-fr","ja-jp","ko-kr","vi-vn","zh-tw"]
color = re.compile(r"#[0-9a-fA-F]{6}\b")


def luminance(hex_color):
    values = [int(hex_color[i:i+2],16)/255 for i in (1,3,5)]
    channels = [s/12.92 if s<=0.04045 else ((s+0.055)/1.055)**2.4 for s in values]
    return sum(c*w for c,w in zip(channels,(0.2126,0.7152,0.0722),strict=True))


def contrast(a,b):
    light,dark = sorted((luminance(a),luminance(b)),reverse=True)
    value = (light+0.05)/(dark+0.05)
    return dict(colors=[a,b],ratio=round(value,6),at_least_4_5=value>=4.5)


def check():
    assert contrast("#FFFFFF","#000000")["ratio"] == 21 and contrast("#6B7280","#6B7280")["ratio"] == 1
    sources=[]
    first=None
    for locale in locales:
        root=f"docs/{locale}/stage-2/frontend/"
        paths=[root+s+"/index.md" for s in ("llm-skills-beautiful","ui-design")]
        skills,ui=map(pm.checked_text,paths)
        palettes=[color.findall(row.upper()) for row in skills if row.startswith("|") and len(color.findall(row))==3]
        assert len(palettes)==6
        i=next(i for i,s in enumerate(ui) if "#4F46E5" in s.upper())
        assert color.findall(ui[i+1].upper())==["#FFFFFF"] and "14px" in ui[i+1] and "600" in ui[i+1]
        if first is None:
            first=palettes
        assert palettes==first
        sources.append(dict(locale=locale,blobs=[pm.INDEX[p]["blob_sha"] for p in paths],button_lines=[i+1,i+2]))
    return dict(commit=pm.MANIFEST["commit"],sources=sources,button=contrast("#FFFFFF","#4F46E5"),
                palettes=[dict(primary=p,accent=a,background=b,white_on_primary=contrast("#FFFFFF",p),
                               primary_on_background=contrast(p,b)) for p,a,b in first],
                selection_colors_as_pair=contrast("#0C0000","#38FFAF"),rule="WCAG 2.2 sRGB relative luminance and contrast ratio; ordinary text, opaque colors")


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
