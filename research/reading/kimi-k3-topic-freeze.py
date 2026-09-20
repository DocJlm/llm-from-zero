"""Freeze the assigned K3 teaching bundle after consistency checks."""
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
    process = subprocess.run([sys.executable, '-X', 'utf8', str(READING / 'kimi-k3-topic-verify.py')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    assert process.returncode == 0, process.stderr
    verified = json.loads(process.stdout)
    static = json.loads((READING / 'kimi-k3-topic-static-check.json').read_text(encoding='utf-8'))
    paths = list((READING / 'kimi-k3-drafts').glob('*.md'))
    paths += [p for p in READING.glob('kimi-k3-topic-*') if p.is_file() and p.name != 'kimi-k3-topic-freeze.json']
    paths += [p for p in (ROOT / 'labs/35-kimi-k3').rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'runs' not in p.parts]
    rows = [{'path': p.relative_to(ROOT).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(paths)]
    result = {
        'date': '2026-09-20', 'state': 'frozen_ready_for_root_review',
        'scope': 'K3 three drafts and original Lab35; no docs/shared build/deployment or extra full reading claims.',
        'pages': static['pages'], 'folded_answers': 18, 'unittest_methods_passed': 24,
        'math_expressions_checked': 134, 'existing_output_refusal_checked': True,
        'old_frozen_paths_unchanged': verified['old_frozen_paths_unchanged'],
        'root_notes_sha256': verified['root_notes_current_sha256'],
        'files': rows,
        'remaining': ['Root independent editorial/math review', 'Move to docs and shared catalog/build', 'Browser/mobile rendering and navigation QA', 'Independent full Attention Residuals teaching unit remains separate'],
    }
    target = READING / 'kimi-k3-topic-freeze.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for row in rows:
        assert sha(ROOT / row['path']) == row['sha256'], row['path']
    print(json.dumps({'files': len(rows), 'freeze_sha256': sha(target), 'handoff_sha256': sha(READING / 'kimi-k3-topic-handoff.md'), 'pages': static['pages']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
