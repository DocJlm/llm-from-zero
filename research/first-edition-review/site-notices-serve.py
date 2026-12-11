"""Run the legal-notice checks on the actual local development or staged server."""
import argparse
from importlib import import_module
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write


def check(mode,cli,folder,review="site-notices"):
    staged=mode=="staged"
    if staged:
        folder=folder.resolve(strict=True)
        build=import_module("site-notices-stage" if review=="site-notices" else review)
        receipt=build.stage.verify(folder)
        assert read(folder/"manifest.json")["uploaded"] is False
    port=4268 if staged else 4269
    if staged:
        command=["node",str(ROOT/"node_modules/vite/bin/vite.js"),"preview","--config","preview.config.mjs",
                 "--outDir",str(folder/"pages")]
    else:
        command=["node",str(ROOT/"node_modules/vitepress/bin/vitepress.js"),"dev","docs"]
    command+=["--host","127.0.0.1","--port",str(port),"--strictPort"]
    work=ROOT/"tmp"/((review if review!="site-notices" else "site-credits")+"-"+mode)
    work.mkdir(exist_ok=True)
    with (work/"server.log").open("wb") as log:
        proc=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                              creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
        try:
            check_url=f"http://127.0.0.1:{port}/llm-from-zero/notices/Inter-OFL.txt"
            expected=(ROOT/"docs/public/notices/Inter-OFL.txt").read_bytes()
            for _ in range(160):
                if proc.poll() is not None:
                    raise RuntimeError((work/"server.log").read_text("utf8",errors="replace")[-1300:])
                try:
                    with urlopen(check_url,timeout=2) as r:
                        assert r.read()==expected
                    break
                except URLError:
                    time.sleep(.4)
            else:
                raise TimeoutError(check_url)
            if review=="site-notices":
                subprocess.run([sys.executable,"-B","-X","utf8",str(HERE/"site-notices-browser.py"),cli,str(port),mode],
                               cwd=ROOT,check=True)
            elif review in ("project-walk","record-weights"):
                build.browser(cli,port,mode,folder)
            else:
                build.browser(cli,port,mode)
            if staged:
                evidence=import_module("site-notices").verify(folder/"pages",port)
                ordinary=read(HERE/"site-notices-ordinary.json")
                assert evidence==ordinary
                files=import_module("pages-rehearsal").compare_downloads(folder,read(HERE/(review+"-build.json")),receipt)
                assert files["checked_zip_targets"]==read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")["archives"]
                routes=import_module("context-routes").check(folder/"pages")
                route_source="context-routes-complete" if review=="site-notices" else review+"-routes"
                assert not routes["missing"] and routes==read(HERE/(route_source+".json"))
                prod=import_module("production-links-20261209")
                prod.DIST=folder/"pages"
                links=prod.check()
                assert links["page_count"]==len(read(prod.CATALOG)) and not links["unresolved_body_targets"] and not links["mismatches"]
                media=import_module("shelf-edition-assets")
                catalog=read(prod.CATALOG)
                assets=media.audit(folder/"pages",catalog)
                assert assets==media.audit(media.NORMAL,catalog)
                assets.pop("pages")
                subprocess.run(["node","--max-old-space-size=6144",str(HERE/"search-parts-pages.mjs"),
                                str(folder),review],cwd=ROOT,check=True,timeout=600)
                queries=read(HERE/(review+"-pages.json"))
                normal_index=read(HERE/(review+"-index.json"))
                assert queries["probes"]==normal_index["priorChecks"]+len(normal_index["hits"])
                ranking={}
                if review in ("heading-return","span-marks","han-titles"):
                    # Record literal order differences. Reject changed membership or a move
                    # between distinct scores in either build, including at the cutoff.
                    subprocess.run(["node","--max-old-space-size=4096",str(HERE/"heading-return-ties.mjs"),
                                    str(folder),review],cwd=ROOT,check=True,timeout=600)
                    ties=read(HERE/(review+"-ties.json"))
                    assert ties["staged"]==digest(HERE/(review+"-pages.json"))
                    ranking=dict(identical_top16=ties["identicalTop16"],changed_top16=queries["changedTop16"],
                                 ties_sha256=digest(HERE/(review+"-ties.json")))
                else:
                    assert not queries["changedTop16"]
                pagers=import_module("course-pagers").verify(cli,folder,review)
                write(HERE/(review+"-pagers.json"),pagers)
                source_links=import_module("model-source-links").verify_rendered(folder/"pages") if review=="pythia-release" else None
                if review in ("m4-cache","teacher-guard"):
                    source_links=import_module("model-source-links").verify_rendered(folder/"pages","m4-cache-source-links.json")
                    paper=import_module("paper-original-links").rendered(folder/"pages", read(HERE/"paper-original-links-20261211.json"))
                    assert paper==read(HERE/"paper-original-ordinary.json")
                if review=="m4-cache":
                    build.paper_directory(cli,port,mode)
                    assert read(HERE/"paper-original-staged-browser.json")==read(HERE/"paper-original-ordinary-browser.json")
                if review in ("probe-storage","nemotron-width","history-state","dsa-reader","claude-repairs","scoring-evidence","token-fields","study-controls","answer-units","view-controls","gradient-steps","rank-shares","glm-windows","glm-outputs","room-study","project-walk","adapter-reload","factuality-units","record-weights","study-routes","heading-return","span-marks","han-titles"):
                    source_links=build.sources(folder/"pages",mode)
                write(HERE/(review+"-staged.json"),dict(commit=receipt["commit"],manifest=receipt["manifest_sha256"],
                      ordinary_report=digest(HERE/"site-notices-ordinary.json"),downloads=files,uploaded=False,
                      body_links=links["body_local_links"],fragments=links["local_fragments"],assets=assets,
                      queries=queries["probes"],source_links=source_links,forward=pagers["forward"],backward=pagers["backward"],
                      boundaries=len(pagers["part_boundaries"]),**ranking))
        finally:
            proc.terminate()
            proc.wait(timeout=30)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["development","staged"])
    parser.add_argument("cli")
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--review",choices=("site-notices","pythia-release","m4-cache","teacher-guard","probe-storage","nemotron-width","history-state","dsa-reader","claude-repairs","scoring-evidence","token-fields","study-controls","answer-units","view-controls","gradient-steps","rank-shares","glm-windows","glm-outputs","room-study","project-walk","adapter-reload","factuality-units","record-weights","study-routes","heading-return","span-marks","han-titles"),default="site-notices")
    args=parser.parse_args()
    if args.mode=="development" and args.review!="site-notices":
        parser.error("This rehearsal uses the staged production output.")
    check(args.mode,args.cli,args.folder,args.review)
