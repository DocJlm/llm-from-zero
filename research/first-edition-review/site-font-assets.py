"""Match every font URL in built CSS, including data URLs, to the installed package bytes."""
import argparse
import base64
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from fontTools.ttLib import TTFont
from part17_reader_zip import ROOT, HERE, write, read


def inspect(dist):
    packages = ROOT / "node_modules"
    sources = list((packages/"vitepress/dist/client/theme-default/fonts").glob("*.woff2"))
    sources += [f for f in (packages/"katex/dist/fonts").iterdir() if f.suffix in (".ttf",".woff",".woff2")]
    by_hash = {sha256(f.read_bytes()).hexdigest():f for f in sources}
    assert len(by_hash)==len(sources)==74
    used = {}
    local_faces = []
    for css in sorted(dist.rglob("*.css")):
        for face in re.findall(r"@font-face\s*\{([^}]*)\}",css.read_text(encoding="utf8")):
            family = re.search(r"font-family:([^;]+)",face)[1]
            urls = re.findall(r"url\(([^)]*)\)",face)
            if not urls:
                local_faces.append(dict(family=family, names=re.findall(r'local\("([^"]+)"\)',face)))
                continue
            for url in urls:
                if url.startswith("data:"):
                    mime, encoded = url.split(",",1)
                    assert mime=="data:font/woff2;base64"
                    data = base64.b64decode(encoded,validate=True)
                    target = "inline in "+css.relative_to(dist).as_posix()
                else:
                    assert url.startswith("/llm-from-zero/assets/") and not urlsplit(url).netloc,url
                    target = url.removeprefix("/llm-from-zero/")
                    data = (dist/target).read_bytes()
                digest = sha256(data).hexdigest()
                source = by_hash[digest]
                with TTFont(BytesIO(data)) as font:
                    names = font["name"]
                    declared = {str(i):names.getDebugName(i) for i in (0,1,5,13,14)}
                assert source.name not in used
                used[source.name] = dict(family=family, path=target, bytes=len(data), sha256=digest,
                                         source=source.relative_to(packages).as_posix(), names=declared)
    assert len(used)==len(by_hash)
    assert len(local_faces)==4 and all(r["family"]=="Punctuation SC" and r["names"] for r in local_faces)
    disk={p.relative_to(dist).as_posix() for p in dist.rglob("*") if p.suffix in (".woff2",".woff",".ttf")}
    assert disk=={r["path"] for r in used.values() if not r["path"].startswith("inline in ")}
    assert all("a52131595" in r["names"]["5"] and "Inter Project Authors" in r["names"]["0"]
               for r in used.values() if r["family"]=="Inter")
    for r in used.values():
        if r["family"].startswith("KaTeX_"):
            assert f'with Reserved Font Name {r["family"]}.' in r["names"]["13"]
            assert "SIL Open Font License, Version 1.1" in r["names"]["13"]
    return dict(packages={n:read(packages/n/"package.json")["version"] for n in ("vitepress","katex")},
                files=len(disk),inline=len(used)-len(disk),local_only=local_faces,fonts=dict(sorted(used.items())))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist",type=Path)
    parser.add_argument("--compare",type=Path)
    args=parser.parse_args()
    row=inspect(args.dist)
    if args.compare:
        other=inspect(args.compare)
        def identities(r):
            return {k:(v["family"],v["sha256"],v["names"]) for k,v in r["fonts"].items()}
        assert identities(other)==identities(row) and other["local_only"]==row["local_only"]
    write(HERE/"site-font-assets.json",row)
    print(row["files"],row["inline"],len(row["local_only"]),Counter(i["family"] for i in row["fonts"].values()))
