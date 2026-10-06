"""Real installed serve command and a Ctrl+C delivered through the owned PTY.

Startup capability is read into memory and redacted before any transcript write.
Wait for READY_FOR_CTRL_C, then send Ctrl+C to this tool-owned console session.
"""
import argparse
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


def main():
    p=argparse.ArgumentParser();p.add_argument('--wheel',type=Path,required=True)
    p.add_argument('--browser',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    env={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}
    env['PYTHONUTF8']='1';records=[];process=None;secret=None
    def save():
        text=json.dumps(records,ensure_ascii=False,indent=2)
        if secret: assert secret not in text
        (out/'commands.json').write_text(text+'\n',encoding='utf-8')
    def run(argv,cwd,open_browser=False):
        options=dict(stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) if open_browser else dict(capture_output=True)
        r=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,**options,text=True,encoding='utf-8',errors='replace',timeout=180)
        records.append(dict(argv=list(map(str,argv)),exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr));save()
        assert r.returncode==0
        return r
    with tempfile.TemporaryDirectory(prefix='lab96-cli-serve-') as temp:
        root=Path(temp);venv=root/'venv';work=root/'workspace'
        run([sys.executable,'-m','venv',venv],root)
        python=venv/'Scripts/python.exe';entry=venv/'Scripts/llm-study.exe'
        run([python,'-m','pip','install',args.wheel.resolve()],root)
        run([entry,'init','--workspace',work,'--json'],root)
        doctor=json.loads(run([entry,'doctor','--workspace',work,'--json'],root).stdout)
        assert doctor['status']=='ready'
        with socket.socket() as reserve:
            reserve.bind(('127.0.0.1',0));port=reserve.getsockname()[1]
        argv=[str(entry),'serve','--workspace',str(work),'--port',str(port),'--json']
        try:
            # No new console/process group: the test PTY's real Ctrl+C reaches
            # both this observer and its own CLI child. Other consoles are untouched.
            process=subprocess.Popen(argv,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                     text=True,encoding='utf-8',bufsize=1)
            startup=json.loads(process.stdout.readline());secret=startup.pop('capability')
            assert urlsplit(startup['url']).port==port
            records.append(dict(argv=argv,pid=process.pid,startup={**startup,'capability':'[REDACTED]'}));save()
            conn=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
            conn.request('GET','/api/status',headers={'Authorization':'Bearer '+secret});r=conn.getresponse();status=json.loads(r.read());conn.close()
            assert r.status==200 and status['frontend_binding']['port']==port
            records.append(dict(actual_status=status));save()
            prefix=[str(args.browser),'--session','lab96-cli-signal']
            for command in (['open',startup['url']],['wait','--load','networkidle'],['screenshot',str(out/'serve-page.png')],['snapshot','-i'],['errors'],['console'],['close']):
                result=run(prefix+command,root,open_browser=command[0]=='open')
                if command==['snapshot','-i']: assert '连接令牌' in result.stdout and '尚未就绪' not in result.stdout
            print(json.dumps(dict(READY_FOR_CTRL_C=True,pid=process.pid,port=port,doctor='ready',capability_archived=False)),flush=True)
            try:
                code=process.wait(timeout=180)
            except KeyboardInterrupt:
                code=process.wait(timeout=20)
            assert code==0, code
            remainder=process.stdout.read();error=process.stderr.read()
            assert secret not in remainder+error
            with socket.socket() as sock:
                sock.settimeout(1);closed=sock.connect_ex(('127.0.0.1',port))!=0
            assert closed
            report=dict(passed=True,real_console_Ctrl_C=True,CLI_exit_code=code,port_closed=closed,
                        code_manifest_sha256=status['code_manifest_sha256'],stdout_after_startup=remainder,
                        stderr=error,actual_owned_pid=process.pid,model_calls=0)
            (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print(json.dumps(report,ensure_ascii=False),flush=True)
        finally:
            if process:
                if process.poll() is None:
                    process.terminate()
                    try:process.wait(timeout=8)
                    except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
                process.stdout.close();process.stderr.close()


if __name__=='__main__': main()
