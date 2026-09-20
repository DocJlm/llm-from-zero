"""Acquire only public metadata/cards, pinned before text acquisition; no datasets/weights."""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone
import urllib.request
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/instruction-tuning-primary/projects'
records = []


def get(url, relative):
    path = BASE / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    reused = path.exists()
    if reused:
        data = path.read_bytes()
        resolved = url  # Already acquired in this task; not a second HTTP response.
    else:
        request = urllib.request.Request(url, headers={'User-Agent': 'llm-from-zero-primary-research/1.0'})
        with urllib.request.urlopen(request, timeout=45) as r:
            data = r.read()
            resolved = r.geturl()
        with path.open('xb') as f:
            f.write(data)
    records.append({'url': url, 'resolved': resolved, 'path': path.relative_to(ROOT).as_posix(),
                    'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'resumed_existing': reused})
    return data


def main():
    # Anonymous GitHub API returned HTTP 403 rate limit on the first attempt.
    # Use Git's blob-free metadata fetch; never check out sample data.
    gitdir = BASE / 'instructgpt/git-metadata'
    if not gitdir.exists():
        subprocess.run(['git', 'clone', '--depth=1', '--filter=blob:none', '--no-checkout', '--single-branch',
                        'https://github.com/openai/following-instructions-human-feedback.git', str(gitdir)], check=True)
    commit = subprocess.check_output(['git', '-C', str(gitdir), 'rev-parse', 'HEAD'], text=True).strip()
    tree = subprocess.check_output(['git', '-C', str(gitdir), 'ls-tree', '-r', '--full-tree', commit])
    treepath = BASE / 'instructgpt/tree.txt'
    if treepath.exists():
        assert treepath.read_bytes() == tree
    else:
        with treepath.open('xb') as f:
            f.write(tree)
    records.append({'url': 'git ls-tree -r --full-tree ' + commit, 'path': treepath.relative_to(ROOT).as_posix(),
                    'bytes': len(tree), 'sha256': hashlib.sha256(tree).hexdigest()})
    for name in ('README.md', 'model-card.md'):
        get(f'https://raw.githubusercontent.com/openai/following-instructions-human-feedback/{commit}/{name}', f'instructgpt/{commit}/{name}')
    info = json.loads(get('https://huggingface.co/api/datasets/GAIR/lima', 'lima/dataset-info.json'))
    revision = info['sha']
    get(f'https://huggingface.co/api/datasets/GAIR/lima/tree/{revision}?recursive=true', 'lima/tree.json')
    # The first unauthenticated raw README request returned HTTP 401. Do not retry
    # protected content, accept terms, download the dataset, or fetch the loader.
    records.append({'url': f'https://huggingface.co/datasets/GAIR/lima/raw/{revision}/README.md',
                    'status': 'HTTP 401 on initial request; no bytes acquired; not retried',
                    'public_card_read_via_web': 'https://huggingface.co/datasets/GAIR/lima'})
    get('https://plms.ai/research/index.html', 'lima/author-project-index.html')
    out = {'acquired_utc': datetime.now(timezone.utc).isoformat(),
           'instructgpt_commit': commit, 'lima_dataset_revision': revision,
           'scope': 'Public cards/tree metadata only; gated LIMA dataset not requested; no external training code executed.',
           'artifacts': records}
    with (ROOT / 'research/manifests/instruction-tuning-primary-projects.json').open('x', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
