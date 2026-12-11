"""Compare every declared code link against the pinned Git tree and rendered anchors."""
from collections import Counter
from hashlib import sha256
from html import unescape
from pathlib import Path
import re
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

NAME = "factuality-units"


def sources(dist):
    receipt = read(HERE/(NAME+"-build.json"))
    commit = receipt["commit"]
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=ROOT)
    assert git("rev-parse",commit+":labs").decode().strip()==receipt["labs"]
    tree = git("ls-tree","-z","-t","-r",commit,"--","labs")
    ids = {}
    for item in tree.split(b"\0"):
        if not item:
            continue
        info,name = item.decode("utf8").split("\t",1)
        mode,kind,oid = info.split()
        ids[name] = (mode,kind,oid)
    catalog = ROOT/"docs/.vitepress/theme/data/catalog.json"
    assert git("show",commit+":docs/.vitepress/theme/data/catalog.json")==catalog.read_bytes()
    checks = []
    for page in read(catalog):
        name = page.get("code")
        if not name:
            assert page["kind"]!="lab" and not page.get("codeLink")
            continue
        mode,kind,oid = ids[name]
        assert mode in ("040000","100644","100755") and kind in ("tree","blob")
        expected = "https://github.com/DocJlm/llm-from-zero/"+kind+"/main/"+name
        assert expected==page["codeLink"], page["id"]
        html = (dist/"zh-cn"/(page["slug"]+".html")).read_text(encoding="utf8")
        links = {unescape(s) for s in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',html)}
        assert expected in links,(page["slug"],expected)
        checks.append([page["id"],page["kind"],name,kind,oid])
    counts = dict(Counter(r[1] for r in checks))
    assert counts==dict(lab=110,course=97,paper=54,model=39)
    return dict(commit=commit, catalog=digest(catalog), labs=receipt["labs"], checker=digest(Path(__file__)),
                git_tree_sha256=sha256(tree).hexdigest(), placements=counts, kinds=dict(Counter(r[3] for r in checks)),
                distinct_targets=len(set(r[2] for r in checks)), checks=checks)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    out = HERE/(NAME+"-code.json")
    if not sys.argv[1:]:
        result=sources(ROOT/"docs/.vitepress/dist")
        write(out,result)
    else:
        result=sources(Path(sys.argv[1]))
        assert result==read(out)
    print(result["placements"],result["kinds"],result["distinct_targets"],digest(out))
