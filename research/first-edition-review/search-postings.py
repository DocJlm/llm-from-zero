"""Use the unchanged search timing driver in a fresh Chromium session for each pass."""
from pathlib import Path
from importlib import import_module
import sys
from part17_reader_zip import ROOT, HERE, read, write, digest

baseline = import_module("local-search-baseline-20261209")
STEM = Path(__file__).stem


def run(phase):
    assert phase in ("before", "after")
    build = read(HERE / (("reading-position" if phase=="before" else STEM) + "-build.json"))
    assert build["exit"]==0
    runs=[]
    for i,(width,theme) in enumerate([(320,"dark"),(1280,"light"),(360,"light"),(1280,"dark")]):
        baseline.WORK=ROOT / ".references" / STEM / phase / str(i)
        runs.append(baseline.browser(width,theme))
    asset=read(ROOT / "research/proof-pages-v1/production-search.json")["asset"]
    script=digest(baseline.SCRIPT)
    if phase=="after":
        old=read(HERE / (STEM+"-before.json"))
        assert old["script"]==script and old["asset"]["documents"]==asset["documents"]
        for a,b in zip(old["runs"],runs,strict=True):
            assert all(a[k]==b[k] for k in ("width","theme","browser"))
            for u,v in zip(a["steps"],b["steps"],strict=True):
                assert all(u[k]==v[k] for k in ("operation","cycle","query","target"))
    return dict(commit=build["commit"],script=script,asset=asset,runs=runs,
                scope="同一台机器本地预览。四次独立 Chromium 会话，每次首次打开、两次重开、三次换词。时间包括自动操作，未限制网速，机器负载、文件缓存和压缩均可能影响结果。")


if __name__=="__main__":
    assert __debug__
    phase=sys.argv[2]
    write(HERE / (STEM+"-"+phase+".json"),run(phase))
