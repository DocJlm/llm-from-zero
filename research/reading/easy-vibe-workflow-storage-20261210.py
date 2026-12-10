"""Observe storage lifetime in two private loopback HTTP origins and a fresh CLI session."""
from contextlib import ExitStack, contextmanager
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

FILE = Path(__file__)
SCRIPT = FILE.with_suffix('.js')
HTML = """<!doctype html><meta charset="utf-8"><title>页码练习</title>
<button onclick="window.open('/child','_blank')">另开同源页</button>""".encode()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(HTML)))
        self.end_headers()
        self.wfile.write(HTML)

    def log_message(self, *args):
        pass


@contextmanager
def origin():
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield 'http://127.0.0.1:'+str(server.server_port)
        finally:
            server.shutdown()
            thread.join()


def run(cli):
    cmd=['node',cli,'-s=storage-'+secrets.token_hex(4)]
    with ExitStack() as stack:
        config={'first':stack.enter_context(origin()),'second':stack.enter_context(origin())}
        assert config['first']!=config['second']
        work=Path(stack.enter_context(TemporaryDirectory()))
        flow=work/'check.js'
        flow.write_bytes(SCRIPT.read_text('utf8').replace('__CONFIG__',json.dumps(config)).encode())
        try:
            subprocess.run(cmd+['open','about:blank'],check=True,capture_output=True,timeout=90)
            result=subprocess.run(cmd+['--raw','run-code','--filename',str(flow)],capture_output=True,timeout=120)
            if result.returncode or not result.stdout.lstrip().startswith(b'{'):
                raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[:1800])
            report=json.loads(result.stdout)
        finally:
            subprocess.run(cmd+['close'],capture_output=True,timeout=60)
    expected={
        'initial':(None,None,False),'after_reload':('7','first',False),
        'child_at_open':('7','first',True),'child_after_edit':('8','second',True),
        'parent_after_edit':('7','second',False),'new_tab':(None,'second',False),
        'other_origin':(None,None,False),'parent_after_close':('7','second',False)
    }
    assert set(report['events'])==set(expected) and not report['unexpected'] and not report['errors']
    for label,(page,edition,opener) in expected.items():
        assert report['events'][label]==dict(page=page,edition=edition,opener=opener),label
    report.update(js_sha256=sha256(SCRIPT.read_bytes()).hexdigest(),driver_sha256=sha256(FILE.read_bytes()).hexdigest(),
                  scope='纯本地虚构页码与版次。检查刷新、带 opener 同源弹窗、独立标签、同机不同端口和关闭子窗口。')
    return report


if __name__=='__main__':
    assert __debug__ and len(sys.argv) in (2,3)
    result=run(sys.argv[1])
    out=FILE.with_suffix('.json')
    if sys.argv[2:]==['--write']:
        out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert not sys.argv[2:]
        saved=json.loads(out.read_bytes())
        assert all(result[k]==v for k,v in saved.items() if k!='browser')
    print(result['browser'],len(result['events']))
