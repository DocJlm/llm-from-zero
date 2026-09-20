"""Execute six independent prose examples, then check metadata and local links."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / 'research/reading/latent-hybrid-drafts'
FINAL = ROOT / 'docs/zh-cn/course/09-modern-architectures'


def resolve(url):
    url = url.split('#', 1)[0]
    if url.startswith('./'):
        candidate = DRAFT / (url[2:] + '.md')
        return candidate if candidate.is_file() else FINAL / (url[2:] + '.md')
    return ROOT / 'docs' / (url.lstrip('/') + '.md')


def verify():
    known = {}
    for directory in (ROOT / 'docs/zh-cn', DRAFT):
        for path in directory.rglob('*.md'):
            match = re.search(r'^id:\s*(\S+)', path.read_text(encoding='utf-8'), re.M)
            if match:
                known[match[1]] = path
    blocks, metadata, links = [], [], []
    with tempfile.TemporaryDirectory(prefix='lab44-prose-') as temp:
        for name, order in [('latent-attention.md', 905), ('hybrid-attention.md', 906)]:
            path = DRAFT / name
            text = path.read_text(encoding='utf-8')
            meta = yaml.safe_load(text.split('---', 2)[1])
            assert meta['kind'] == 'course' and meta['order'] == order
            prose = re.sub(r'```[\s\S]*?```', '', text)
            assert len(re.findall(r'^# ', prose, re.M)) == 1
            assert text.count('<details>') == text.count('</details>') == 6
            assert text.count('<summary>') == text.count('</summary>') == 6
            for key in meta['related'] + [p['id'] for p in meta['prerequisites']]:
                assert key in known, (name, key)
            for prerequisite in meta['prerequisites']:
                actual = resolve(prerequisite['link'])
                assert actual.is_file(), (name, actual)
                target_id = re.search(r'^id:\s*(\S+)', actual.read_text(encoding='utf-8'), re.M)[1]
                assert target_id == prerequisite['id'], (name, target_id)
            for url in re.findall(r'\]\(((?:/zh-cn/|\./)[^)]+)\)', text):
                target = resolve(url)
                assert target.is_file(), (name, url)
                links.append(dict(page=name, url=url, actual_source=str(target.relative_to(ROOT))))
            for index, code in enumerate(re.findall(r'```python\s*\n(.*?)\n```', text, re.S), 1):
                program = Path(temp) / f'{path.stem}-{index}.py'
                program.write_text(code, encoding='utf-8')
                result = subprocess.run([sys.executable, '-X', 'utf8', str(program)], cwd=temp,
                                        capture_output=True, text=True, encoding='utf-8', check=True)
                assert not result.stderr, result.stderr
                blocks.append(dict(page=name, block=index, stdout=result.stdout))
            metadata.append(dict(page=name, id=meta['id'], order=order, answer_containers=6,
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        assert len(blocks) == 6
        expected = [
            '[4.0, 2.0]\n[0.25, 3.5]\n',
            '[0.25, 3.5, 3.75]\n',
            '[1.697056, 1.131371]\n[1.176697, 0.784465]\n',
            'LL [2, 3, 4, 5, 6]\nGL [0, 1, 2, 3, 4, 5, 6]\nLG [0, 1, 2, 3, 4, 5, 6]\nLLL [0, 1, 2, 3, 4, 5, 6]\n',
            '原缓存 112 112\n尾部视图 48 112\n紧凑副本 48 48\n',
            '[0.166667, 0.333333, 0.5]\n1.666667\n']
        assert [b['stdout'] for b in blocks] == expected
        lab = ROOT / 'labs/44-latent-hybrid'
        check = subprocess.run([sys.executable, '-X', 'utf8', str(lab / 'check_examples.py')], cwd=temp,
                               capture_output=True, text=True, encoding='utf-8', check=True)
        independent = subprocess.run([sys.executable, '-X', 'utf8', str(lab / 'verify_saved.py')], cwd=temp,
                                     capture_output=True, text=True, encoding='utf-8', check=True)
    return dict(status='passed', date='2026-09-20', metadata=metadata, links=links, python_blocks=blocks,
                checks_stdout=check.stdout, checks_stderr=check.stderr,
                independent_saved_recalculation=json.loads(independent.stdout),
                answers='12 containers counted; all 12 answers separately read and manually recalculated by author. Container checks do not prove answer correctness.',
                scope='Six independently executed Python blocks; 31 behaviour checks; independent scalar saved-run verification; other cwd and refusal to overwrite. No site build/browser/GPU/training.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify()
    if args.output:
        with args.output.open('x', encoding='utf-8') as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
