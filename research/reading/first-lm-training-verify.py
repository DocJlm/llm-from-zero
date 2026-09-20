"""Validate the two drafts' runnable blocks, local links and Lab30 checks.

Default prints only. --output creates a new file; it never replaces a report.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
DRAFTS = ROOT / 'research/reading/first-lm-training-drafts'
DEST = ROOT / 'docs/zh-cn/course/07-first-training'
NAMES = ['from-documents-to-training.md', 'reading-training-results.md']


def run():
    results = []
    draft_files = {name: (DRAFTS / name if (DRAFTS / name).exists() else DEST / name) for name in NAMES}
    links = []
    with tempfile.TemporaryDirectory() as directory:
        for name, page in draft_files.items():
            text = page.read_text(encoding='utf-8')
            assert text.count('<details>') == text.count('</details>') == 6
            prose = re.sub(r'```.*?```', '', text, flags=re.S)
            assert len(re.findall(r'^# ', prose, re.M)) == 1
            for index, source in enumerate(re.findall(r'```python\s*\n(.*?)\n```', text, re.S), 1):
                script = Path(directory) / f'{page.stem}-{index}.py'
                script.write_text(source, encoding='utf-8')
                process = subprocess.run([sys.executable, '-X', 'utf8', str(script)], cwd=ROOT,
                                         capture_output=True, text=True, encoding='utf-8', check=True)
                results.append({'page': name, 'block': index, 'stdout': process.stdout, 'stderr': process.stderr})
            urls = re.findall(r'\]\((/zh-cn/[^)#]+|\./[^)#]+)(?:#[^)]*)?\)', text)
            urls += re.findall(r'^\s+link:\s+(/zh-cn/\S+|\./\S+)', text, re.M)
            for url in urls:
                if url.startswith('/zh-cn/'):
                    path = ROOT / 'docs' / (url.lstrip('/') + '.md')
                else:
                    target = url[2:] + '.md'
                    path = draft_files.get(target, DEST / target)
                assert path.is_file(), (page, url, path)
                links.append({'page': name, 'url': url})
    check = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'labs/30-first-lm-training/check_examples.py')],
                           cwd=ROOT, capture_output=True, text=True, encoding='utf-8', check=True)
    independent_path = ROOT / 'research/reading/first-lm-training-independent-validation.json'
    independent = json.loads(independent_path.read_text(encoding='utf-8'))
    assert independent['status'] == 'passed'
    formal = ROOT / 'labs/30-first-lm-training/outputs/formal-20260920/report.json'
    assert independent['report_sha256'] == hashlib.sha256(formal.read_bytes()).hexdigest()
    # The six complete generated strings are quotations of this original run.
    report = json.loads(formal.read_text(encoding='utf-8'))
    chapter = draft_files[NAMES[1]].read_text(encoding='utf-8')
    for sample in report['initial_generation'] + report['selected']['generation'] + report['last_generation']:
        assert '\n' + sample['text'] + '\n' in chapter
    return {'status': 'passed', 'date': '2026-09-20', 'python_blocks': results,
            'links': links, 'unittest_stdout': check.stdout, 'unittest_stderr': check.stderr,
            'independent_validation_file': str(independent_path.relative_to(ROOT)),
            'independent_validation_sha256': hashlib.sha256(independent_path.read_bytes()).hexdigest(),
            'generated_quotes_match_formal_run': 6,
            'details_containers': 12,
            'exercise_scope': '12 containers counted by script; mathematical/semantic answers were separately read and checked by author, not proved by container count',
            'scope': 'no site build or browser checks; no dependency changes; independent full run verification was executed separately'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = run()
    payload = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        with args.output.open('x', encoding='utf-8') as stream:
            stream.write(payload)
    print(payload)
