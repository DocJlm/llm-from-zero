"""A real curl client and a loopback-only fixture. No model, GPU, image upload or external URL."""
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread

OUT = Path(__file__).resolve().parents[2]/'.references/self-hunyuan3d-20261214'
NOT_FOUND = b'{"detail":"Not Found"}'  # A fabricated 22-byte error for this experiment.
MIME = 'model/gltf-binary'


def fixture(triangle):
    doc = dict(asset=dict(version='2.0'))
    binary = b''
    if triangle:
        # A single position-only, non-indexed triangle, with no external files.
        xyz = struct.pack('<9f', 0, 0, 0, 1, 0, 0, 0, 1, 0)
        doc.update(buffers=[dict(byteLength=len(xyz))], bufferViews=[dict(buffer=0, byteLength=len(xyz))],
                   accessors=[dict(bufferView=0, componentType=5126, count=3, type='VEC3',
                                   min=[0, 0, 0], max=[1, 1, 0])],
                   meshes=[dict(primitives=[dict(attributes=dict(POSITION=0))])],
                   nodes=[dict(mesh=0)], scenes=[dict(nodes=[0])], scene=0)
        binary = struct.pack('<I4s', len(xyz), b'BIN\0') + xyz
    data = json.dumps(doc, separators=(',', ':')).encode()
    data += b' '*(-len(data) % 4)
    pieces = struct.pack('<I4s', len(data), b'JSON') + data + binary
    return struct.pack('<4sII', b'glTF', 2, 12+len(pieces)) + pieces


def inspect(data):
    """Screen these examples only. Never use this as a general scene or mesh validator."""
    if len(data) < 20 or data[:4] != b'glTF':
        return 'not glTF'
    version, size, length, kind = struct.unpack_from('<III4s', data, 4)
    if version != 2 or size != len(data) or size % 4:
        return 'header mismatch'
    if kind != b'JSON' or length % 4 or 20+length > size:
        return 'first chunk mismatch'
    try:
        doc = json.loads(data[20:20+length])
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 'invalid JSON'
    if not isinstance(doc, dict) or not doc.get('meshes'):
        return 'no mesh entry'
    if data != fixture(True):
        return 'unverified mesh'
    return 'known triangle'


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, mime, body):
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(404, 'application/json', NOT_FOUND)

    def do_POST(self):
        if self.path != '/generate':
            return self.reply(404, 'application/json', NOT_FOUND)
        key = self.rfile.read(int(self.headers['Content-Length']))
        mime, data = {
            b'json': ('application/json', b'{"state":"pending"}'),
            b'cut': (MIME, fixture(True)[:-4]),
            b'empty': (MIME, fixture(False)),
            b'triangle': (MIME, fixture(True)),
        }[key]
        self.reply(200, mime, data)


def run():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    curl = shutil.which('curl')
    if not curl:
        raise RuntimeError('curl required')
    binary = subprocess.check_output([curl, '-q', '--version']).split()[1].decode()
    cases = [('root', [], 0, 'not glTF'), ('root', ['--fail-with-body'], 22, 'not glTF'),
             ('json', [], 0, 'not glTF'), ('cut', [], 0, 'header mismatch'),
             ('empty', [], 0, 'no mesh entry'), ('triangle', [], 0, 'known triangle')]
    results = []
    with TemporaryDirectory() as tmp, HTTPServer(('127.0.0.1', 0), Handler) as server:
        base = f'http://127.0.0.1:{server.server_port}'
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for i, (key, options, returncode, expected) in enumerate(cases):
                name = Path(tmp)/f'case-{i}.glb'
                post = key != 'root'
                args = ['--data-binary', key] if post else []
                path = '/generate' if post else '/'
                trial = subprocess.run([curl, '-q', '--noproxy', '*', '--max-time', '8', '--silent',
                                        '--show-error', *options, '-o', str(name), '--write-out',
                                        '%{http_code} %{content_type}', *args, base+path],
                                       capture_output=True, timeout=12)
                assert trial.returncode == returncode, trial.stderr.decode('utf8', 'replace')[:120]
                code, mime = trial.stdout.decode().split()
                data = name.read_bytes()
                assert code == ('200' if post else '404') and inspect(data) == expected
                assert mime == ('application/json' if key in ('root', 'json') else MIME)
                if not post:
                    assert data == NOT_FOUND and len(data) == 22
                results.append(dict(method='POST' if post else 'GET', path=path, scenario=key,
                                    flags=options, exit_code=trial.returncode, status=int(code), media_type=mime,
                                    file_bytes=len(data), sha256=sha256(data).hexdigest(), check=expected))
        finally:
            server.shutdown()
            worker.join()
    return dict(curl=binary, loopback_only=True, upstream_executed=False, script=sha256(Path(__file__).read_bytes()).hexdigest(),
                cases=results)


if __name__ == '__main__':
    result = run()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'http.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    for case in result['cases']:
        print(case['scenario'], case['status'], case['exit_code'], case['file_bytes'], case['check'])
