"""Compare the license text shipped in a VitePress build with its lockfile and installed originals."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urljoin
from urllib.request import urlopen

from part17_reader_zip import ROOT, digest, read, write

BASE = "/llm-from-zero/"
CREDITS = "zh-cn/resources/#site-credits"
FONTS = ("Inter-OFL.txt","KaTeX-fonts-OFL.txt")
DEPENDENCIES = "dependencies.txt"
FONT_SOURCES = {
    "Inter-OFL.txt":"262481e844521b326f5ecd053e59b98c8b2da78c8ee1bdbb6e8174305e54935a",
    "KaTeX-fonts-OFL.txt":"7f675f19fc4c2551b5119e4c192502230aa770a8c0a11b5ac73efd2cc4129cb9"
}


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag=="a" and values.get("href"):
            self.hrefs.append(values["href"])
        if values.get("id"):
            self.ids.add(values["id"])


def dependencies(file):
    entries = read(ROOT/"package-lock.json")["packages"]
    versions = {}
    for key,entry in entries.items():
        if "node_modules/" in key and "version" in entry:
            name = entry.get("name",key.rsplit("node_modules/",1)[1])
            versions.setdefault((name,entry["version"]),[]).append(key)
    content = file.read_text(encoding="utf8")
    headers = list(re.finditer(r"^## ([^ \n]+) - ([^ \n]+)(?: \(([^\n]+)\))?$",content,re.M))
    result = {}
    for i,header in enumerate(headers):
        name,version,license_id = header.groups()
        paths = versions[name,version]
        end = headers[i+1].start() if i+1<len(headers) else len(content)
        body = content[header.end():end].strip()
        verified = []
        without_text = []
        for path in paths:
            folder = ROOT/path
            if not folder.is_dir():
                continue
            meta = read(folder/"package.json")
            if (meta["name"],meta["version"],meta.get("license")) != (name,version,license_id):
                continue
            candidates = [p for p in folder.iterdir() if p.is_file() and re.match(r"^(?:licen[cs]e|copying)",p.name,re.I)]
            if not candidates:
                without_text.append(path)
            for p in candidates:
                if p.read_text(encoding="utf-8-sig").strip()==body:
                    verified.append(p.relative_to(ROOT).as_posix())
        assert (body and verified) or (not body and without_text), (name,version,license_id)
        assert name+"@"+version not in result
        result[name+"@"+version] = dict(identifier=license_id, text_bytes=len(body.encode()),
                                         original=verified, declared_only=without_text if not body else [])
    assert {"minisearch","vitepress","@vue/runtime-core"} <= {key.rsplit("@",1)[0] for key in result}
    return result


def verify(dist, port=None):
    reader = Anchors()
    reader.feed((dist/"zh-cn/resources/index.html").read_text(encoding="utf8"))
    assert "site-credits" in reader.ids
    urls = {urljoin(BASE+"zh-cn/resources/",href) for href in reader.hrefs}
    home = Anchors()
    home.feed((dist/"zh-cn/index.html").read_text(encoding="utf8"))
    assert BASE+CREDITS in home.hrefs
    files = {}
    for name in (*FONTS,DEPENDENCIES,"fastdom-MIT.txt"):
        local = "notices/"+name
        assert BASE+local in urls,(local,urls)
        source=dist/local
        sha=digest(source)
        if name in FONTS:
            assert sha == FONT_SOURCES[name] == digest(ROOT/"docs/public"/local)
        if name=="fastdom-MIT.txt":
            upstream=(ROOT/"node_modules/fastdom/README.md").read_bytes().split(b"## License\n\n",1)[1]
            assert source.read_bytes()==upstream and sha==digest(ROOT/"docs/public"/local)
        if port:
            with urlopen(f"http://127.0.0.1:{port}"+BASE+local,timeout=30) as response:
                assert response.status==200 and sha256(response.read()).hexdigest()==sha
                assert response.headers.get_content_type()=="text/plain"
        files[name] = dict(bytes=source.stat().st_size,sha256=sha)
    packages=dependencies(dist/"notices"/DEPENDENCIES)
    declaration_only={k for k,v in packages.items() if not v["text_bytes"]}
    assert declaration_only=={"fastdom@1.0.12"}, declaration_only
    packages["fastdom@1.0.12"]["supplement"]="notices/fastdom-MIT.txt"
    return dict(files=files,packages=packages,scope="Generated client-module list and the two font notices. A lockfile entry alone is not evidence that a dependency is included in the client.")


if __name__=="__main__":
    assert __debug__
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist",type=Path)
    parser.add_argument("--port",type=int)
    parser.add_argument("--save",type=Path)
    args=parser.parse_args()
    report=verify(args.dist.resolve(strict=True),args.port)
    if args.save:
        write(args.save,report)
    print(len(report["packages"]),[k for k,r in report["packages"].items() if not r["text_bytes"]],report["files"])
