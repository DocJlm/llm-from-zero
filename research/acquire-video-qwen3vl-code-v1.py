"""Pin official Qwen video utility and Transformers source; do not execute it."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-video/qwen3vl-code-v1'
OUT = ROOT / 'research/manifests/multimodal-video-qwen3vl-code-v1.json'
TF_COMMIT = '47b0e478f324b54f177ea7998a0791870fdd0324'
FILES = {
    'QwenLM/Qwen3-VL': [
        'README.md', 'LICENSE', 'qwen-vl-utils/README.md', 'qwen-vl-utils/pyproject.toml',
        'qwen-vl-utils/src/qwen_vl_utils/__init__.py',
        'qwen-vl-utils/src/qwen_vl_utils/vision_process.py'],
    'huggingface/transformers': [
        'LICENSE', 'src/transformers/models/qwen3_vl/processing_qwen3_vl.py',
        'src/transformers/models/qwen3_vl/video_processing_qwen3_vl.py',
        'src/transformers/models/qwen3_vl/modeling_qwen3_vl.py',
        'src/transformers/models/qwen3_vl/configuration_qwen3_vl.py',
        'src/transformers/models/qwen3_vl/modular_qwen3_vl.py',
        'src/transformers/models/qwen2_vl/image_processing_qwen2_vl.py',
        'docs/source/en/model_doc/qwen3_vl.md'],
}


def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}


def main():
    if DEST.exists() or OUT.exists():
        raise SystemExit('Preserve existing intake; inspect any partial result.')
    DEST.mkdir(parents=True)
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    record = {'acquired_at': datetime.now(timezone.utc).isoformat(), 'complete': False,
              'reading_state': 'not_read', 'model_execution': False, 'repositories': [],
              'installed_transformers_version': importlib.metadata.version('transformers')}

    def fetch(url, path):
        with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=40) as response:
            data, effective_url = response.read(), response.url
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return {**identity(path), 'url': url, 'effective_url': effective_url}

    try:
        for repo, paths in FILES.items():
            label = 'qwen' if repo.startswith('QwenLM/') else 'transformers'
            ref = 'main' if label == 'qwen' else TF_COMMIT
            metadata = fetch(f'https://api.github.com/repos/{repo}/commits/{ref}', DEST / label / 'commit.json')
            commit = json.loads((ROOT / metadata['path']).read_text(encoding='utf-8'))
            sha = commit['sha']
            if label == 'transformers':
                assert sha == TF_COMMIT
            entry = {'repository': repo, 'commit': sha, 'commit_date': commit['commit']['committer']['date'],
                     'metadata': metadata, 'files': []}
            record['repositories'].append(entry)
            for source in paths:
                asset = fetch(f'https://raw.githubusercontent.com/{repo}/{sha}/{source}', DEST / label / 'source' / source)
                asset['upstream_path'] = source
                asset['lines'] = len((ROOT / asset['path']).read_text(encoding='utf-8').splitlines())
                asset['reading_state'] = 'not_read'
                if label == 'transformers' and source.startswith('src/transformers/'):
                    installed = Path(importlib.metadata.distribution('transformers').locate_file(source.removeprefix('src/')))
                    asset['matches_installed_file'] = installed.is_file() and installed.read_bytes() == (ROOT / asset['path']).read_bytes()
                entry['files'].append(asset)
                OUT.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
        record['complete'] = True
    except Exception as exc:
        record['error'] = repr(exc)
        raise
    finally:
        OUT.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps({'repositories': [{'repository': r['repository'], 'commit': r['commit'],
                                      'files': len(r['files'])} for r in record['repositories']],
                      'read': False, 'executed': False}))


if __name__ == '__main__':
    main()
