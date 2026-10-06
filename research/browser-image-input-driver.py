"""Record real browser actions for the bounded chapter1601 review."""
import os as _book_tool_os
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

SESSION = 'image1601'
EXE = (_book_tool_os.environ.get('LLM_BOOK_AGENT_BROWSER') or _book_tool_os.path.expanduser('~') + '\\AppData\\Local\\npm-cache\\_npx\\6de2aa2fded2970c\\node_modules\\agent-browser\\bin\\agent-browser-win32-x64.exe')
OUT = Path('research/image-input-browser-v1')
URL = 'http://127.0.0.1:4295/llm-from-zero/zh-cn/course/16-multimodal/image-inputs'


def call(label, command, script=None, emit=True):
    OUT.mkdir(exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    timer = time.monotonic()
    result = subprocess.run([EXE,'--session',SESSION,*command],input=script,
                            encoding='utf-8',errors='strict',capture_output=True,timeout=50)
    record = dict(label=label,started_utc=started,elapsed_seconds=time.monotonic()-timer,
                  command=command,stdin_script=script,exit_code=result.returncode,
                  stdout=result.stdout,stderr=result.stderr)
    with (OUT/'calls.jsonl').open('a',encoding='utf-8') as f:
        f.write(json.dumps(record,ensure_ascii=False)+'\n')
    value=result.stdout
    for _ in range(2):
        try:value=json.loads(value) if isinstance(value,str) else value
        except ValueError:break
    if emit:
        printed=value
        if command[0]=='snapshot' and isinstance(value,str):
            printed={'lines':len(value.splitlines()),'controls':[line for line in value.splitlines() if any(x in line for x in ('searchbox','option "','收藏','搜索教程','上一节','零基础入门大模型','打开配套实验','查看图','答案：','像素','处理路线','解码','方向','颜色与透明度','裁剪','缩放与边框'))]}
        print(json.dumps(dict(label=label,exit_code=result.returncode,result=printed,stderr=result.stderr),ensure_ascii=False),flush=True)
    assert result.returncode==0,record
    return value


def evaluate(label,script,emit=True):
    return call(label,['eval','--stdin'],script,emit)


def snapshot(label):
    return call(label,['snapshot','-i'])


def save(name,value):
    p=OUT/name
    with p.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')


def start():
    OUT.mkdir(exist_ok=True)
    assert not (OUT/'start.json').exists()
    # The Windows browser daemon must not inherit an anonymous captured pipe.
    with (OUT/'start.stdout').open('xb') as stdout,(OUT/'start.stderr').open('xb') as stderr:
        child=subprocess.Popen([EXE,'--session',SESSION,'open',URL],stdin=subprocess.DEVNULL,
                               stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
        code=child.wait(timeout=50)
    save('start.json',dict(pid=child.pid,exit_code=code,url=URL,
                          stdout=(OUT/'start.stdout').read_text(encoding='utf-8'),
                          stderr=(OUT/'start.stderr').read_text(encoding='utf-8')))
    assert code==0
    call('initial_networkidle',['wait','--load','networkidle'])
    snapshot('initial_snapshot')
    smoke=evaluate('initial_smoke',"""(() => ({url:location.href,title:document.title,bodyLength:document.body.innerText.trim().length,h1:document.querySelector('.vp-doc h1')?.textContent,overlay:!!document.querySelector('vite-error-overlay,.vite-error-overlay'),rootWidth:document.documentElement.clientWidth,rootScrollWidth:document.documentElement.scrollWidth}))()""")
    assert smoke['bodyLength']>5000 and not smoke['overlay'] and smoke['url']==URL
    call('initial_screenshot',['screenshot',str((OUT/'initial.png').resolve())])
    errors=call('initial_errors',['errors']);console=call('initial_console',['console'])
    save('smoke.json',dict(page=smoke,errors=errors,console=console))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--start',action='store_true')
    parser.add_argument('--label')
    parser.add_argument('--script',type=Path)
    parser.add_argument('command',nargs=argparse.REMAINDER)
    args=parser.parse_args()
    if args.start:start()
    else:
        commands=args.command[1:] if args.command and args.command[0]=='--' else args.command
        call(args.label,commands,args.script.read_text(encoding='utf-8') if args.script else None)
