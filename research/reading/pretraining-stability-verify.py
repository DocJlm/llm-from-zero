"""Run prose blocks separately and verify Lab39 from an unrelated working directory."""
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
DRAFT = ROOT / 'research/reading/pretraining-stability-drafts'
FINAL = ROOT / 'docs/zh-cn/course/08-data-pretraining'
NAMES = ['training-stability.md', 'continued-pretraining.md']


def verify():
    known_ids = set()
    for directory in [ROOT / 'docs/zh-cn', DRAFT,
                      ROOT / 'research/reading/data-mixture-packing-drafts']:
        for path in directory.rglob('*.md'):
            found = re.search(r'^id:\s*(\S+)', path.read_text(encoding='utf8'), re.M)
            if found:
                known_ids.add(found.group(1))
    blocks, links, metadata, results = [], [], [], {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in NAMES:
            path = DRAFT / name
            if not path.exists():
                path = FINAL / name
            text = path.read_text(encoding='utf8')
            meta = yaml.safe_load(text.split('---', 2)[1])
            assert meta['id'] in known_ids and meta['kind'] == 'course'
            assert meta['order'] in [805, 806]
            prose = re.sub(r'```.*?```', '', text, flags=re.S)
            assert len(re.findall(r'^# ', prose, re.M)) == 1
            assert text.count('<details>') == text.count('</details>') == 6
            assert text.count('<summary>') == text.count('</summary>') == 6
            metadata.append(dict(page=name, id=meta['id'], order=meta['order'], answer_containers=6))
            for rid in meta['related'] + [p['id'] for p in meta['prerequisites']]:
                assert rid in known_ids, rid
            urls = re.findall(r'\]\((/zh-cn/[^)#]+|\.\.?/[^)#]+)(?:#[^)]*)?\)', text)
            urls += [p['link'] for p in meta['prerequisites']]
            for url in urls:
                if url.startswith('/zh-cn/'):
                    target = ROOT / 'docs' / (url.lstrip('/') + '.md')
                else:
                    target = (FINAL / (url + '.md')).resolve()
                    if not target.exists() and url.startswith('./'):
                        for alternative in [DRAFT, ROOT / 'research/reading/data-mixture-packing-drafts']:
                            candidate = alternative / (url[2:] + '.md')
                            if candidate.exists():
                                target = candidate
                                break
                assert target.is_file(), (name, url, target)
                links.append(dict(page=name, url=url, target=target.relative_to(ROOT).as_posix()))
            for number, source in enumerate(re.findall(r'```python\s*\n(.*?)\n```', text, re.S), 1):
                code = Path(tmp) / f'{path.stem}-{number}.py'
                code.write_text(source, encoding='utf8')
                result = subprocess.run([sys.executable, '-X', 'utf8', str(code)], cwd=tmp,
                                        capture_output=True, text=True, encoding='utf8', check=True)
                blocks.append(dict(page=name, block=number, stdout=result.stdout, stderr=result.stderr))
        assert len(blocks) == 4
        assert blocks[0]['stdout'].splitlines() == ['5.0', '[1.2, 1.6]', 'True']
        assert blocks[1]['stdout'].splitlines() == ['1 0.0006', '5 0.003', '20 0.003', '21 0.002865', '40 0.0003']
        assert blocks[2]['stdout'].splitlines() == ['new_only 1920 0 1920', 'replay 960 960 1920']
        assert blocks[3]['stdout'].splitlines() == ['[True, False, True]']
        for script in ['check_examples.py', 'verify_saved.py']:
            p = ROOT / 'labs/39-pretraining-stability' / script
            result = subprocess.run([sys.executable, '-X', 'utf8', str(p)], cwd=tmp,
                                    capture_output=True, text=True, encoding='utf8', check=True)
            results[script] = json.loads(result.stdout)
            assert not result.stderr, result.stderr
    report = ROOT / 'labs/39-pretraining-stability/outputs/cpu-two-backends-20260920/report.json'
    main = ROOT / 'labs/39-pretraining-stability/stability.py'
    return dict(status='passed', date='2026-09-20', python_blocks=blocks, links=links, metadata=metadata,
                lab_checks=results, formal_report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),
                main_sha256=hashlib.sha256(main.read_bytes()).hexdigest(),
                answers='12 details containers checked structurally; 12 answers read and recalculated separately by author, not proven by container counting',
                alternate_cwd='All four prose blocks plus check_examples and full verify_saved ran from a temporary directory outside the repository; verify_saved also checks CLI output refusal there',
                scope='CPU float64/float32; no GPU, API, dependency edit or shared website build')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify()
    if args.output:
        with args.output.open('x', encoding='utf8', newline='\n') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write('\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
