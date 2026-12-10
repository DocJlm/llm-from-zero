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


def check(mode,cli,folder):
    staged=mode=="staged"
    if staged:
        folder=folder.resolve(strict=True)
        build=import_module("site-notices-stage")
        receipt=build.stage.verify(folder)
        assert read(folder/"manifest.json")["uploaded"] is False
    port=4268 if staged else 4269
    if staged:
        command=["node",str(ROOT/"node_modules/vite/bin/vite.js"),"preview","--config","preview.config.mjs",
                 "--outDir",str(folder/"pages")]
    else:
        command=["node",str(ROOT/"node_modules/vitepress/bin/vitepress.js"),"dev","docs"]
    command+=["--host","127.0.0.1","--port",str(port),"--strictPort"]
    work=ROOT/"tmp"/("site-credits-"+mode)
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
            subprocess.run([sys.executable,"-B","-X","utf8",str(HERE/"site-notices-browser.py"),cli,str(port),mode],
                           cwd=ROOT,check=True)
            if staged:
                evidence=import_module("site-notices").verify(folder/"pages",port)
                ordinary=read(HERE/"site-notices-ordinary.json")
                assert evidence==ordinary
                files=import_module("pages-rehearsal").compare_downloads(folder,read(HERE/"site-notices-build.json"),receipt)
                assert files["checked_zip_targets"]==158
                write(HERE/"site-notices-staged.json",dict(commit=receipt["commit"],manifest=receipt["manifest_sha256"],
                      ordinary_report=digest(HERE/"site-notices-ordinary.json"),downloads=files,uploaded=False))
        finally:
            proc.terminate()
            proc.wait(timeout=30)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=["development","staged"])
    parser.add_argument("cli")
    parser.add_argument("--folder",type=Path)
    args=parser.parse_args()
    check(args.mode,args.cli,args.folder)
