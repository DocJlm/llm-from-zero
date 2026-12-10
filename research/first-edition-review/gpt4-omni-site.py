"""Check the rendered Chinese book routes, source links, math and the new reader exercises."""
from importlib import import_module
import re
import subprocess
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write

BOOK = ROOT / "docs/zh-cn"
MODEL = "models/gpt4-to-omni"
PAPER = "papers/gpt4-scaling"
EXPECTED = {MODEL:["232 320 408","232 320 1112"], PAPER:["0.625 0.6931 0.5","0.625 0.47 0.625"]}


def verify(cli):
    static = import_module("production-links-20261209")
    audit = static.check()
    assert not audit["mismatches"] and not audit["unresolved_body_targets"]
    articles = {}
    catalog = read(static.CATALOG)
    for name, expected in EXPECTED.items():
        page = BOOK / (name + ".md")
        code, = re.findall(r"^~~~python\n(.*?)^~~~",page.read_text(encoding="utf8"),re.M|re.S)
        lines = subprocess.check_output([sys.executable,"-B","-I","-S","-X","utf8","-c",code]).decode().splitlines()
        lines = [v for v in lines if v]
        assert lines == expected
        item, = [record for record in catalog if record["slug"] == name]
        path = static.DIST / "zh-cn" / (name + ".html")
        with urlopen("http://127.0.0.1:4270/llm-from-zero/zh-cn/"+name,timeout=30) as response:
            html = response.read()
            assert response.status == 200 and path.read_bytes()==html
        assert b"katex-error" not in html and all(row["url"].startswith("https://") for row in item["sources"])
        articles[name]=dict(source=digest(page),html=digest(path),listing=lines, sources=item["sources"])
    script=HERE/"gpt4-omni-reader.js"
    browser=import_module("kimi-sparse").exercise(cli,script)
    assert {r["width"] for r in browser["observed"]}=={320,1280} and not browser["errors"]
    evidence=dict(tree=subprocess.check_output(["git","rev-parse","HEAD:docs"],cwd=ROOT).decode().strip(),
                  catalog=audit["catalog"],counts=audit["kinds"],pages=audit["page_count"],body_links=audit["body_local_links"],
                  local_fragments=audit["local_fragments"],metadata=audit["checked"],missing=audit["unresolved_body_targets"],
                  mismatches=audit["mismatches"],static_checker=audit["checker"], articles=articles,browser=browser,browser_script=digest(script))
    write(HERE/"gpt4-omni-site.json",evidence)
    print(evidence["counts"],evidence["body_links"],evidence["local_fragments"])


if __name__=="__main__":
    verify(sys.argv[1])
