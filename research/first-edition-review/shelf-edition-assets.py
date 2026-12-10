"""Compare each rendered math annotation and each static reader image across two complete builds."""
import base64
from collections import Counter
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, unquote_to_bytes, urljoin, urlsplit
from xml.etree import ElementTree

from PIL import Image

from part17_reader_zip import ROOT, HERE, read, write

SITE = "/llm-from-zero/"
NORMAL = ROOT/"docs/.vitepress/dist"


class Media(HTMLParser):
    def __init__(self):
        super().__init__()
        self.resources=[]

    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=="img":
            assert attrs.get("src"),attrs
            self.resources.append(("img",attrs["src"],attrs.get("alt","")))
        if tag in ("img","source") and "srcset" in attrs:
            # The catalog currently uses a plain local source URL for the mobile picture.
            for candidate in attrs["srcset"].split(","):
                path=candidate.strip().split()
                assert 0<len(path)<=2 and not path[0].startswith("data:"),candidate[:100]
                self.resources.append(("srcset",path[0],attrs.get("media","")))


def signature(data):
    return sha256(data).hexdigest()


def inspect_image(data):
    if data.lstrip().startswith((b"<svg",b"<?xml",b"<!--")):
        svg=ElementTree.fromstring(data)
        assert svg.tag.rsplit("}",1)[-1]=="svg"
        return "SVG"
    with Image.open(BytesIO(data)) as opened:
        assert opened.width>0 and opened.height>0
        kind=opened.format
        opened.verify()
    return kind


def audit(folder,catalog):
    pages={}
    by_address={}
    formats=Counter()
    refs=Counter()
    images=set()
    counts=Counter()
    for row in catalog:
        slug=row["slug"]
        raw=(folder/"zh-cn"/(slug+".html")).read_text(encoding="utf8")
        body,sep,end=raw.partition("<main")
        assert sep,slug
        main,sep,_=end.partition("</main>")
        assert sep and "katex-error" not in main and not re.search(r'<span[^>]+\bv-html=',main),slug
        math=re.findall(r'<annotation encoding="application/x-tex">(.*?)</annotation>',main,re.S)
        n=len(math)
        assert main.count('<span class="katex-mathml">')==len(re.findall(r"<math\b",main))==main.count(
            '<span class="katex-html" aria-hidden="true">')==n,slug
        display=re.findall(r'<span class="katex-display[^"]*"[^>]*>',main)
        assert all('tabindex="0"' in s and 'role="group"' in s and 'aria-label="公式，较宽时可左右滚动"' in s for s in display),slug
        counts["formulas"]+=n
        counts["display_formulas"]+=len(display)
        parser=Media()
        for item in re.findall(r"<(?:img|source)\b[^>]*>",main):
            parser.feed(item)
        entries=[]
        for place,src,label in parser.resources:
            if src.startswith("data:"):
                header,content=src.split(",",1)
                assert header.startswith("data:image/")
                addr=src
                if addr not in by_address:
                    data=base64.b64decode(content) if ";base64" in header else unquote_to_bytes(content)
                    by_address[addr]=(signature(data),inspect_image(data))
            else:
                url=urlsplit(urljoin(SITE.rstrip("/")+row["link"],src))
                assert not url.scheme and not url.netloc and url.path.startswith(SITE),(slug,src)
                addr=unquote(url.path[len(SITE):])
                if addr not in by_address:
                    path=(folder/addr).resolve(strict=True)
                    assert path.is_relative_to(folder.resolve()) and path.is_file(),(slug,addr)
                    data=path.read_bytes()
                    by_address[addr]=(signature(data),inspect_image(data))
            digest,fmt=by_address[addr]
            formats[fmt]+=1
            refs[place]+=1
            images.add(digest)
            entries.append([place,label,digest])
        encoded=json.dumps([list(map(unescape,math)),entries],ensure_ascii=False,separators=(",",":")).encode()
        pages[slug]=[n,len(display),len(entries),signature(encoded)]
    return dict(pages=pages,counts=counts,image_references=refs,image_formats=formats,distinct_image_bytes=len(images))


def compare(folder):
    catalog=read(ROOT/"docs/.vitepress/theme/data/catalog.json")
    default=audit(NORMAL,catalog)
    staged=audit(folder/"pages",catalog)
    assert default==staged
    assert len(default["pages"])==523
    report=dict(commit=read(HERE/"shelf-chart-build.json")["commit"],pages=len(catalog),counts=default["counts"],
                image_references=default["image_references"],image_formats=default["image_formats"],
                distinct_image_bytes=default["distinct_image_bytes"],per_page=default["pages"],
                scope="SSR main only. Page signatures bind ordered TeX annotation text, image bytes and alt/media labels. Dynamic image choices have separate browser checks.")
    write(HERE/"shelf-edition-assets.json",report)
    print(report["pages"],report["counts"],report["image_references"],report["image_formats"],report["distinct_image_bytes"])


if __name__=="__main__":
    assert __debug__
    compare(Path(sys.argv[1]).resolve(strict=True))
