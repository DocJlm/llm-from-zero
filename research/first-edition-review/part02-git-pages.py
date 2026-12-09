"""Audit the current staged output against the immediately preceding regular production build."""
import re
import subprocess
import sys
from importlib import import_module
from pathlib import Path

from part17_reader_zip import ROOT,HERE,digest,read,write

review=import_module("pages-rehearsal-verify")
deploy=review.deploy
COMPONENT="docs/.vitepress/theme/components/GitVersions.vue"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def compare(folder):
    baseline=read(HERE/"part02-git-merge-build.json")
    stage=read(HERE/"part02-git-fit-build.json")
    tests=read(HERE/"part02-git-fit-test.json")
    assert stage["commit"]==tests["commit"] and tests["exit"]==tests["fail"]==tests["skipped"]==0
    assert tests["pass"]==579
    a,b=baseline["commit"],stage["commit"]
    assert git("diff","--name-only",a,b,"--","docs","scripts","package.json","package-lock.json").decode().splitlines()==[COMPONENT]
    first,second=[git("show",commit+":"+COMPONENT).partition(b"<style scoped>") for commit in (a,b)]
    assert first[:2]==second[:2] and first[1] and first[2]!=second[2]
    assert b"white-space: nowrap" in second[2]
    assert git("show",b+":"+COMPONENT)==(ROOT/COMPONENT).read_bytes()
    regular=read(HERE/"part02-git-merge-render.json")
    assert regular["commit"]==baseline["commit"]
    dist=folder/"pages"
    staged=review.verify_site(dist)
    normal=regular["checks"]
    assert normal["checks"]==staged["checks"] and normal["extra_sitemap"]==staged["extra_sitemap"]
    def index(site,info):
        path=site/"assets/chunks"/info["search"]["name"]
        assert digest(path)==info["search"]["sha256"]
        return review.sections(path)
    ids=index(deploy.NORMAL,normal)
    assert ids==index(dist,staged) and len(ids)==regular["search_sections"]
    for slug,chapter in regular["pages"].items():
        path=("zh-cn/labs/" if slug=="count-model-parameters" else "zh-cn/course/02-computer-python/")+slug+".html"
        assert digest(deploy.NORMAL/path)==chapter["html"]
        def code(folder):
            html=(folder/path).read_text("utf8").split("<main",1)[1].split("</main>",1)[0]
            return re.findall(r'<pre\b[^>]*>.*?<code\b[^>]*>(.*?)</code>.*?</pre>',html,re.S)
        assert code(deploy.NORMAL)==code(dist) and len(code(dist))==chapter["blocks"]
    report=deploy.compare_downloads(folder,baseline,stage)
    for package in read(review.ARCHIVE)["files"]:
        assert digest(deploy.NORMAL/package["path"])==package["sha256"]
    return dict(regular=a,staged=b,component_style_only=COMPONENT,site=staged,search_sections=len(ids),
                downloads=report,scope="仅在确认两次构建的站点和打包输入只改一个组件样式后比较。复核各版本的索引路径、三页高亮代码、目录链接和实验包。未创建标签或发布附件。")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("requires assertions")
    folder=Path(sys.argv[1]).resolve(strict=True)
    assert folder.parent==(ROOT/"tmp").resolve() and folder.name.startswith("pages-")
    result=compare(folder)
    write(Path(__file__).with_suffix(".json"),result)
    print(result["search_sections"],{k:v for k,v in result["downloads"].items() if k!="routes"})
