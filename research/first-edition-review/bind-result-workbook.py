"""Follow two real search results and compare every member of the downloaded workbook."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import secrets
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SCRIPT = Path(__file__).with_suffix('.js')
URL = 'http://127.0.0.1:4268/llm-from-zero/zh-cn'
ARTICLE = 'docs/zh-cn/course/15-applications/agent-control-loop.md'


def check(cli, work, width, theme, meta):
    settings = dict(root=URL, work=work.as_posix(), width=width, theme=theme)
    flow = work/'flow.js'
    flow.write_bytes(SCRIPT.read_text('utf8').replace('__CONFIG__',json.dumps(settings)).encode())
    cmd = ['node',cli,'-s=workbook-'+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+['open','about:blank'],check=True,capture_output=True,timeout=90)
        result = subprocess.run(cmd+['--raw','run-code','--filename',str(flow)],capture_output=True,timeout=150)
        if result.returncode or not result.stdout.strip().startswith(b'{'):
            raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[:2300])
        report = json.loads(result.stdout)
    finally:
        subprocess.run(cmd+['close'],capture_output=True,timeout=60)
    archive = work/'assistant-workbook.zip'
    assert len(report['hits'])==2 and not report['errors'] and not report['external']
    assert digest(archive)==meta['sha256'] and archive.stat().st_size==meta['bytes']
    with ZipFile(archive) as z:
        prefix = 'assistant-workbook/'
        assert len(z.namelist())==len(meta['members']) and set(z.namelist())=={prefix+n for n in meta['members']}
        for name,expected in meta['members'].items():
            assert sha256(z.read(prefix+name)).hexdigest()==expected,name
        assert z.read(prefix+ARTICLE)==(ROOT/ARTICLE).read_bytes()
    report.update(bytes=meta['bytes'],sha256=meta['sha256'],members=len(meta['members']),article=meta['members'][ARTICLE])
    return report


if __name__=='__main__':
    assert __debug__
    folder = Path(sys.argv[2]).resolve(strict=True)
    stage = import_module('joint-evidence-stage')
    stage.RECEIPT = HERE/'bind-result-stage.json'
    receipt = stage.verify(folder)
    meta = read(HERE/'part15-control-bundle.json')
    path = Path(meta['archive']).relative_to('docs/public')
    assert digest(folder/'pages'/path)==digest(ROOT/'docs/.vitepress/dist'/path)==digest(ROOT/meta['archive'])==meta['sha256']
    runs = []
    for width,theme in [(320,'dark'),(390,'light'),(1280,'light')]:
        with TemporaryDirectory() as temp:
            runs.append(check(sys.argv[1],Path(temp),width,theme,meta))
        print(width,runs[-1]['members'],flush=True)
    write(SCRIPT.with_suffix('.json'),dict(commit=receipt['commit'],manifest=receipt['manifest_sha256'],
          driver=digest(Path(__file__)),script=digest(SCRIPT),runs=runs,
          scope='本地分包预览。三种模拟视口经搜索打开两个新锚点，点击站内实验包，逐项核对 ZIP 内容和课文。'))
