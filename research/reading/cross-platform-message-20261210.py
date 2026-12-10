"""Read a fixed reply through tabs.sendMessage in an isolated test extension."""
from contextlib import contextmanager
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
FLOW = FILE.with_suffix('.js')
ROUTE = '/message-contract-practice'
REPLY = dict(content='12 / 9 / 6', title='课堂练习')


class Lesson(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != ROUTE:
            self.send_error(404)
            return
        body = b'<!doctype html><title>Message contract</title>'
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@contextmanager
def local_page():
    with ThreadingHTTPServer(('127.0.0.1', 0), Lesson) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}{ROUTE}'
        finally:
            server.shutdown()
            thread.join()


def run(cli, executable):
    with TemporaryDirectory() as directory, local_page() as url:
        work = Path(directory)
        ext = work / 'fixture'
        ext.mkdir()
        manifest = dict(manifest_version=3, name='Local message contract', version='1.0',
                        background={'service_worker':'worker.js'},
                        host_permissions=['http://127.0.0.1/*'],
                        content_scripts=[dict(matches=['http://127.0.0.1'+ROUTE], js=['lesson.js'])])
        (ext/'manifest.json').write_text(json.dumps(manifest), encoding='utf8')
        (ext/'worker.js').write_text('chrome.runtime.onInstalled.addListener(() => {})', encoding='utf8')
        fixture = "chrome.runtime.onMessage.addListener((msg, sender, send) => { if(msg.kind==='practice') send(REPLY) })"
        (ext/'lesson.js').write_text(fixture.replace('REPLY', json.dumps(REPLY)), encoding='utf8')
        args = ['--disable-extensions-except='+str(ext), '--load-extension='+str(ext)]
        launch = dict(executablePath=str(executable), args=args, ignoreDefaultArgs=['--disable-extensions'])
        config = work/'config.json'
        config.write_text(json.dumps(dict(browser=dict(browserName='chromium',launchOptions=launch))), encoding='utf8')
        flow = work/'exercise.js'
        flow.write_bytes(FLOW.read_text('utf8').replace('__CONFIG__',json.dumps(dict(url=url))).encode())
        cmd = ['node', cli, '-s=message-'+secrets.token_hex(4)]
        try:
            opened = subprocess.run(cmd+['open','about:blank','--config',str(config),'--profile',str(work/'profile')],
                                    capture_output=True, timeout=90)
            if opened.returncode or b'### Error' in opened.stdout:
                raise RuntimeError((opened.stdout+opened.stderr).decode('utf8','replace')[:1600])
            checked = subprocess.run(cmd+['--raw','run-code','--filename',str(flow)], capture_output=True,timeout=90)
            if checked.returncode or not checked.stdout.lstrip().startswith(b'{'):
                raise RuntimeError((checked.stdout+checked.stderr).decode('utf8','replace')[:1800])
            row = json.loads(checked.stdout)
        finally:
            subprocess.run(cmd+['close'], capture_output=True, timeout=60)
    assert row['reply']==REPLY and row['arrayRead']=='TypeError'
    assert row['guard']==dict(unavailable=False, downloadable=False, downloading=False, available=False)
    row['scripts'] = {p.name:sha256(p.read_bytes()).hexdigest() for p in (FILE,FLOW)}
    return row


if __name__=='__main__':
    assert __debug__ and sys.argv[3:] in ([],['--write'])
    result = run(sys.argv[1], Path(sys.argv[2]).resolve(strict=True))
    out = FILE.with_suffix('.json')
    if sys.argv[3:]:
        out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        earlier = json.loads(out.read_bytes())
        assert all(v==earlier[k] for k,v in result.items() if k!='browser')
    print(json.dumps(result,ensure_ascii=False))
