"""Stop the loopback server between visits. No model creation or extension installation."""
from contextlib import contextmanager
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
from socket import create_connection
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

FILE = Path(__file__)
FLOW = FILE.with_suffix('.js')
WORKER = """
self.addEventListener('install', e => e.waitUntil(
  caches.open('book-v1').then(c => c.addAll(['/book/lesson', '/book/terms.json']))))
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()))
self.addEventListener('fetch', e => e.respondWith(
  caches.match(e.request).then(hit => hit || fetch(e.request))))
self.addEventListener('message', e => {
  if (e.data === 'summarizer-type') e.ports[0].postMessage(typeof self.Summarizer)
})
"""
RESOURCES = {
    '/plain': ('text/html', '<title>Online control</title>'),
    '/book/lesson': ('text/html', '<title>Lesson</title><p>Read the definition</p>'),
    '/book/terms.json': ('application/json', '{"term":"token","edition":2}'),
    '/book/online-only': ('text/plain', 'Present only on the server'),
    '/book/worker.js': ('text/javascript', WORKER),
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in RESOURCES:
            self.send_error(404)
            return
        media, body = RESOURCES[self.path]
        raw = body.encode()
        self.send_response(200)
        self.send_header('Content-Type', media + '; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


@contextmanager
def serving():
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


def run_flow(cmd, tmp, port, phase):
    url = f'http://127.0.0.1:{port}'
    source = FLOW.read_text('utf8').replace('__CONFIG__', json.dumps(dict(root=url, phase=phase)))
    target = tmp / 'probe.js'
    target.write_bytes(source.encode())
    result = subprocess.run(cmd + ['--raw', 'run-code', '--filename', str(target)], capture_output=True, timeout=100)
    if result.returncode or not result.stdout.lstrip().startswith(b'{'):
        raise RuntimeError((result.stdout + result.stderr).decode('utf8', 'replace')[:2000])
    return json.loads(result.stdout)


def check(cli):
    command = ['node', cli, '-s=offline-' + secrets.token_hex(4)]
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        try:
            subprocess.run(command + ['open', 'about:blank'], check=True, capture_output=True, timeout=90)
            with serving() as port:
                before = run_flow(command, tmp, port, 'prepare')
            try:
                connection = create_connection(('127.0.0.1', port), timeout=10)
            except ConnectionRefusedError:
                pass
            else:
                connection.close()
                raise RuntimeError('HTTP port still accepts connections')
            after = run_flow(command, tmp, port, 'reopen')
        finally:
            subprocess.run(command + ['close'], capture_output=True, timeout=50)
    assert before['plainStatus'] == 200 and before['firstFromWorker'] is False
    assert before['installed']['assets'] == ['/book/lesson', '/book/terms.json']
    assert after == dict(status=200, reopenedFromWorker=True, againFromWorker=True, recovered='8', plainFailed=True,
                         offline=dict(saved='7', cached=dict(term='token', edition=2), missing=dict(error='TypeError'),
                                      removed=True, afterDelete=dict(error='TypeError')))
    return dict(before=before, origin_server_stopped=True, after=after,
                scripts={p.name:sha256(p.read_bytes()).hexdigest() for p in (FILE, FLOW)})


if __name__ == '__main__':
    assert __debug__ and sys.argv[2:] in ([], ['--write'])
    report = check(sys.argv[1])
    out = FILE.with_suffix('.json')
    if sys.argv[2:] == ['--write']:
        out.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    else:
        earlier = json.loads(out.read_bytes())
        assert report['scripts'] == earlier['scripts'] and report['after'] == earlier['after']
    print(json.dumps(report, ensure_ascii=False))
