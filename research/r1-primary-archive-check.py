"""Inspect official DOI archive names only, without extracting or running its content."""
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/r1-primary'

def main():
    record = json.loads((BASE / 'zenodo-record.json').read_text(encoding='utf-8'))
    assert len(record['files']) == 1
    source = record['files'][0]
    url = source['links']['self']
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as response:
        data = response.read()
    assert len(data) == source['size']
    assert 'md5:' + hashlib.md5(data).hexdigest() == source['checksum']
    path = BASE / 'zenodo-v1.0.0.zip'
    with path.open('xb') as handle:
        handle.write(data)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = [{'path': entry.filename, 'bytes': entry.file_size, 'crc32': entry.CRC} for entry in archive.infolist()]
    result = {
        'created_utc': datetime.now(timezone.utc).isoformat(), 'url': url,
        'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(), 'zenodo_md5_matched': True,
        'state': 'member_names_read_only_no_content_extracted', 'members': members,
        'preceding_failed_check': {
            'url': 'https://api.github.com/repos/deepseek-ai/DeepSeek-R1/git/trees/v1.0.0?recursive=1',
            'result': 'GitHub unauthenticated rate limit; no file obtained',
        },
    }
    output = ROOT / 'research/manifests/r1-primary-archive-check.json'
    with output.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
