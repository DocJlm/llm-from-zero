from pathlib import Path
from http.client import HTTPConnection
from zipfile import ZipFile
import hashlib
import io
import json

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
site_path = 'labs/operation-order/operation-order-v1.zip'
copies = {
    'research': ROOT/'research/operation-order-cpu-v1/package-v2/operation-order-v1.zip',
    'public': ROOT/'docs/public'/site_path,
    'dist': ROOT/'docs/.vitepress/dist'/site_path,
    'browser': ROOT/'.references/magistral-pages-v1/browser-download.zip',
}
connection = HTTPConnection('127.0.0.1', 4263, timeout=30)
connection.request('GET', '/llm-from-zero/' + site_path)
response = connection.getresponse()
assert response.status == 200
downloads = {key:path.read_bytes() for key,path in copies.items()}
downloads['http'] = response.read()
connection.close()
expected = '6bee3655bc18e335508097af03a513876466918b05c888d0afc3765997c1c5d4'
checks = {}
for key, data in downloads.items():
    digest = hashlib.sha256(data).hexdigest()
    assert digest == expected and data == downloads['research']
    with ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == 24
        package = json.loads(archive.read('operation-order-v1/PACKAGE-MANIFEST.json'))
        for name, record in package['files'].items():
            content = archive.read('operation-order-v1/' + name)
            assert len(content) == record['bytes']
            assert hashlib.sha256(content).hexdigest() == record['sha256']
    checks[key] = {'bytes':len(data), 'sha256':digest, 'members':24}
(HERE/'download.json').write_text(json.dumps(checks,indent=2)+'\n', encoding='utf8')
print('Five copies and all 24 members matched.')
