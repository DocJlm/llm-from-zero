"""Read only the official release tree and DOI deposit metadata; no weights or datasets."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/r1-primary'
COMMIT = '0cf78561f1d51c84a21b2190626b21116d5c68bb'

def main():
    records = []
    targets = [
        ('github-tree.json', f'https://api.github.com/repos/deepseek-ai/DeepSeek-R1/git/trees/{COMMIT}?recursive=1'),
        ('zenodo-record.json', 'https://zenodo.org/api/records/15753193'),
    ]
    for name, url in targets:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'llm-from-zero-source-check'})
            with urllib.request.urlopen(req, timeout=30) as response:
                data = response.read()
            obj = json.loads(data)
            path = BASE / name
            with path.open('xb') as handle:
                handle.write(data)
            records.append({'path': path.relative_to(ROOT).as_posix(), 'url': url,
                            'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                            'state': 'acquired_metadata_not_body_read'})
            if name == 'github-tree.json':
                print(json.dumps({'truncated': obj.get('truncated'), 'tree': obj.get('tree')}, ensure_ascii=False))
            else:
                print(json.dumps({'metadata': obj.get('metadata'), 'files': obj.get('files')}, ensure_ascii=False))
        except Exception as exc:
            records.append({'url': url, 'error': type(exc).__name__ + ': ' + str(exc)})
            print(records[-1])
    output = ROOT / 'research/manifests/r1-primary-release-metadata.json'
    with output.open('x', encoding='utf-8') as handle:
        json.dump({'created_utc': datetime.now(timezone.utc).isoformat(), 'github_commit': COMMIT,
                   'records': records}, handle, ensure_ascii=False, indent=2)
        handle.write('\n')

if __name__ == '__main__':
    main()
