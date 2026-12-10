"""Exercise the feedback example in a local browser using the project's Playwright CLI."""
import json
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import HERE, ROOT, digest, read, write

SCRIPT = Path(__file__).with_suffix('.js')
OUT = ROOT/'output/playwright'/SCRIPT.stem
BASE = 'http://127.0.0.1:4267/llm-from-zero/zh-cn'


def check(cli, work, width, theme):
    shot = OUT / f'pair-{width}.png'
    config = dict(root=BASE,width=width,theme=theme,screenshot=shot.as_posix())
    flow = work/'flow.js'
    flow.write_bytes(SCRIPT.read_text('utf8').replace('__CONFIG__',json.dumps(config)).encode())
    cmd = ['node',cli,'-s=feedback-'+secrets.token_hex(4)]
    try:
        subprocess.run(cmd+['open','about:blank'],capture_output=True,check=True,timeout=90)
        result = subprocess.run(cmd+['--raw','run-code','--filename',str(flow)],capture_output=True,timeout=150)
        if result.returncode or not result.stdout.lstrip().startswith(b'{'):
            raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[:2400])
        row = json.loads(result.stdout)
    finally:
        subprocess.run(cmd+['close'],capture_output=True,timeout=60)
    row['screenshot'] = {shot.relative_to(ROOT).as_posix():digest(shot)}
    print(width,theme,flush=True)
    return row


if __name__=='__main__':
    assert __debug__
    OUT.mkdir(parents=True,exist_ok=True)
    build=read(HERE/(SCRIPT.stem+'-build.json'))
    assert build['exit']==0
    with TemporaryDirectory() as work:
        rows=[check(sys.argv[1],Path(work),w,t) for w,t in [(320,'dark'),(390,'light'),(1280,'light')]]
    write(SCRIPT.with_suffix('.json'),dict(commit=build['commit'],script=digest(SCRIPT),driver=digest(Path(__file__)),runs=rows))
