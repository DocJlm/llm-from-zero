"""Start a loopback-only preview, compare the two search indexes and verify the staged reader controls."""
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write


def preview(folder,cli):
    verify=import_module("shelf-chart-stage")
    verify.check(folder)
    import_module("shelf-edition-assets").compare(folder)
    work=ROOT/"tmp/shelf-pages-browser"
    work.mkdir(exist_ok=True)
    port="4268"
    pages=folder/"pages"
    startup=["node",str(ROOT/"node_modules/vite/bin/vite.js"),"preview","--config","preview.config.mjs",
             "--host","127.0.0.1","--port",port,"--strictPort","--outDir",str(pages)]
    with (work/"preview.log").open("wb") as logfile:
        process=subprocess.Popen(startup,cwd=ROOT,stdout=logfile,stderr=subprocess.STDOUT,
                                 creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
        try:
            url="http://127.0.0.1:"+port+"/llm-from-zero/zh-cn/labs/shelf-chart"
            for _ in range(100):
                if process.poll() is not None: raise RuntimeError("preview failed; inspect preview.log")
                try:
                    with urlopen(url,timeout=2) as response:
                        assert response.read()==(pages/"zh-cn/labs/shelf-chart.html").read_bytes()
                    break
                except URLError: time.sleep(.2)
            else: raise TimeoutError("local preview did not become ready")
            subprocess.run(["node","--max-old-space-size=6144",str(HERE/"search-parts-pages.mjs"),str(folder),"shelf-chart"],
                           cwd=ROOT,check=True,timeout=600)
            index=read(HERE/"shelf-chart-pages.json")
            rows=read(ROOT/"labs/192-chart-evidence/results.json")["rows"]
            template=(HERE/"shelf-chart-reader.js").read_text(encoding="utf8")
            script=work/"reader.js"
            script.write_text(template.replace("127.0.0.1:4270","127.0.0.1:4268").replace(
                "__CONFIG__",json.dumps(dict(rows=rows,work=work.as_posix()))),encoding="utf8")
            exercise=import_module("kimi-sparse").exercise
            ui=exercise(cli,script)
            assert not ui["errors"] and [r["states"] for r in ui["checked"]]==[60,60,60]
            archive=work/"shelf-chart.zip"
            assert digest(archive)==read(HERE/"shelf-chart-site.json")["download_sha256"]
            manifest=read(folder/"manifest.json")
            asset,=(r for r in manifest["release"] if r["path"].endswith("/finetuning-experiments.zip"))
            local=folder/"release"/Path(asset["path"]).name
            assert local.is_file() and digest(local)==asset["sha256"]
            config=dict(asset=local.as_posix(),url=asset["url"],bytes=asset["bytes"],sha256=asset["sha256"])
            check=work/"release.js"
            check.write_text((HERE/"shelf-chart-release-link.js").read_text(encoding="utf8").replace(
                "__CONFIG__",json.dumps(config)),encoding="utf8")
            attachment=exercise(cli,check)
            report=dict(commit=read(HERE/"shelf-chart-stage.json")["commit"],uploaded=manifest["uploaded"],browser=ui,
                queries=index["probes"],changed_top16=index["changedTop16"],parts=index["parts"],documents=index["documents"],
                site_archive=digest(archive),simulated_release_link=attachment,
                screenshots={str(w):digest(work/f"shelf-{w}.png") for w in (320,390,1280)})
            write(HERE/"shelf-chart-stage-browser.json",report)
            print(report["queries"],report["changed_top16"],report["simulated_release_link"]["response"],flush=True)
            pagers=import_module("course-pagers").verify(cli,folder,"shelf-chart")
            write(HERE/"shelf-chart-pagers.json",pagers)
            print(pagers["forward"],pagers["backward"],len(pagers["part_boundaries"]),flush=True)
        finally:
            process.terminate()
            process.wait(timeout=30)


if __name__=="__main__":
    assert __debug__
    preview(Path(sys.argv[1]).resolve(strict=True),str(Path(sys.argv[2]).resolve(strict=True)))
