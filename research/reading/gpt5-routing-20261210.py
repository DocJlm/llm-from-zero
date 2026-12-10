"""Identify the official 2025 release pages and the separately dated arXiv v1 introduction."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from bs4 import BeautifulSoup

HERE=Path(__file__).resolve().parent
REF=HERE.parents[1]/".references/gpt5-routing-history"
INPUTS={
    "overview.html": ("https://openai.com/index/introducing-gpt-5/","26d0511d0c56386df0a77332bbc4d30ddf5e114e64b3488a70812938608fe420"),
    "developers.html": ("https://openai.com/index/introducing-gpt-5-for-developers/","3da1481545a559a21e60859cb07589cdcdaf332e4167fb167c66a3a0fcd96008"),
    "card-page.html": ("https://openai.com/index/gpt-5-system-card/","e8a4ab4e3ff9f518581b452aa7d13b38109cccd8a2dc14f62b7825e5bd346c49"),
    "card-v1.pdf": ("https://arxiv.org/pdf/2601.03267v1","e61961134fd440c3578067a0e876d66d490d5e31adfe56570741416cc89b6430"),
}


def check():
    originals, texts = [], {}
    for file,(url,expected) in INPUTS.items():
        raw=(REF/file).read_bytes()
        assert sha256(raw).hexdigest()==expected
        originals.append(dict(file=file,bytes=len(raw),sha256=expected,url=url))
        if file.endswith(".html"):
            main=BeautifulSoup(raw,"html.parser").find("main")
            texts[file]=" ".join(main.stripped_strings)
    for phrase in ("conversation type", "tool needs", "measured correctness", "mini version"):
        assert phrase in texts["overview.html"] and phrase in texts["card-page.html"]
    for phrase in ("direct access", "parallel test time compute", "gpt-5-thinking-nano"):
        assert phrase in texts["card-page.html"]
    for phrase in ("verbosity", "CharXiv Reasoning", "python tool"):
        assert phrase.lower() in texts["developers.html"].lower()
    def page(number):
        raw=subprocess.check_output(["pdftotext","-f",str(number),"-l",str(number),"-layout","-enc","UTF-8",str(REF/"card-v1.pdf"),"-"])
        return " ".join(raw.decode("utf8").split())
    cover=page(1)
    assert "19 Dec 2025" in cover and "August 13, 2025" in cover
    introduction=page(5)
    names=["gpt-5-main","gpt-5-main-mini","gpt-5-thinking","gpt-5-thinking-mini","gpt-5-thinking-nano","gpt-5-thinking-pro"]
    for name in names:
        assert name in introduction
    return dict(originals=originals, landing_date="2025-08-07",pdf_cover="2025-08-13",arxiv_v1="2025-12-19",
                physical_intro_page=5,printed_intro_page=4,table=1,roles=names,
                scope="发布文的统一系统、开发者文中的计算档与可见输出篇幅、系统卡网页导言及 PDF v1 封面、引言与表 1。")


if __name__=="__main__":
    result=check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["landing_date"],result["pdf_cover"],result["arxiv_v1"])
