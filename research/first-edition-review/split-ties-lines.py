"""Count rendered text lines for all six preset buttons across widths and font settings."""
from importlib import import_module
from pathlib import Path
import json
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

ui = import_module("split-ties")
HEREFILE = Path(__file__)
SCRIPT = HEREFILE.with_suffix(".js")
WIDTHS = [320,344,350,360,375,390,412,460,540,598,600,620,640,768,959,960,1024,1180,1280,1440,1920]


def test(cli,phase):
    assert phase in ("before","after")
    after = phase == "after"
    root = ui.URL.replace("4267","4268") if after else ui.URL
    data = read(HERE/("split-ties-fit-stage.json" if after else "split-ties-build.json"))
    work = ROOT/".references/split-ties-fit"/phase
    work.mkdir(exist_ok=True,parents=True)
    flow = work/"lines.js"
    flow.write_bytes(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(dict(root=root,widths=WIDTHS))).encode())
    cmd = ["node",cli,"-s=lines-"+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+["open",root+"/"],check=True,capture_output=True,timeout=110)
        proc=subprocess.run(cmd+["--raw","run-code","--filename",str(flow)],capture_output=True,timeout=220)
        (work/"run.log").write_bytes(proc.stdout+proc.stderr)
        if proc.returncode or not proc.stdout.strip().startswith(b"{"):
            raise RuntimeError((proc.stdout+proc.stderr).decode("utf8","replace")[:1350])
        report=json.loads(proc.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not report["errors"]
    samples=report["samples"]
    assert [r[:2] for r in samples]==[[w,f] for f in range(16,23) for w in WIDTHS]
    wrap=[r for r in samples if r[4]!="111111"]
    overflow=sum(r[-1] for r in samples)
    print(phase,len(samples),len(wrap),overflow,wrap[:4],flush=True)
    report.update(commit=data["commit"],script=digest(SCRIPT),driver=digest(HEREFILE),wrapped=len(wrap),
                  overflow=overflow,fields=["viewport","font_px","container_px","columns","text_lines_per_button","overflow"],
                  scope="逐档调整字号，改变视口宽度。逐按钮统计文字 Range 的非零宽度矩形所在行。仅测试本地 Chromium 与可用字体。")
    write(HERE/f"split-ties-{phase}.json",report)
    if after:
        before=read(HERE/"split-ties-before.json")
        assert all(report[k]==before[k] for k in ("script","driver","browser"))
        assert [r[:3] for r in before["samples"]]==[r[:3] for r in samples]
        assert not wrap and not overflow
        ui.URL=root
        ui.OUT=ROOT/"output/playwright/split-ties-fit"
        ui.WORK=ROOT/".references/split-ties-fit"
        ui.OUT.mkdir(parents=True,exist_ok=True)
        result=[ui.browser(cli,w,t) for w,t in [(320,"dark"),(360,"light"),(1280,"light")]]
        old=read(HERE/"split-ties.json")
        assert digest(ui.SCRIPT)==old["script"] and digest(Path(ui.__file__))==old["runner"]
        for a,b in zip(old["runs"],result,strict=True):
            assert all(a[k]==b[k] for k in a if k!="shots")
        write(HERE/"split-ties-fit-ui.json",dict(commit=data["commit"],runs=result,script=old["script"],
              runner=old["runner"],caller=digest(HEREFILE),scope=old["scope"]))


if __name__=="__main__":
    assert __debug__
    test(*sys.argv[1:])
