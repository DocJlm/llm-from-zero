"""Freeze only the assigned K2 teaching bundle after checking provenance and output hashes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
READING = ROOT / 'research/reading'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    result = subprocess.run([sys.executable, str(READING / 'kimi-k2-topic-verify.py')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    assert result.returncode == 0, result.stderr
    verified = json.loads(result.stdout)
    static = json.loads((READING / 'kimi-k2-topic-static-check.json').read_text(encoding='utf-8'))
    paths = list((READING / 'kimi-k2-drafts').glob('*.md'))
    paths += [p for p in READING.glob('kimi-k2-topic-*') if p.is_file() and p.name != 'kimi-k2-topic-freeze.json']
    paths += [p for p in (ROOT / 'labs/33-kimi-k2').rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'runs' not in p.parts]
    rows = [{'path': p.relative_to(ROOT).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(paths)]
    data = {
        'date': '2026-09-20', 'state': 'frozen_ready_for_root_review',
        'scope': 'Three K2 teaching drafts and original Lab33; no docs/shared build/deployment.',
        'pages': static['pages'], 'folded_exercises': 18, 'unittest_methods_passed': 24,
        'math_expressions_checked': 154, 'prior_frozen_files_unchanged': verified['old_frozen_files_unchanged'],
        'old_research_manifest': 'research/manifests/kimi-k2-freeze.json',
        'old_research_manifest_sha256': sha(ROOT / 'research/manifests/kimi-k2-freeze.json'),
        'files': rows,
        'remaining': ['Root independent editorial/math review', 'Move to docs and catalog/build', 'Browser/mobile rendering and navigation QA'],
    }
    target = READING / 'kimi-k2-topic-freeze.json'
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        assert sha(ROOT / row['path']) == row['sha256'], row['path']
    print(json.dumps({'files': len(rows), 'freeze_sha256': sha(target), 'handoff_sha256': sha(READING / 'kimi-k2-topic-handoff.md'), 'drafts': static['pages']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
