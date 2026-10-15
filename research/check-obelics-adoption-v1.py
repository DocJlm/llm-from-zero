"""Offline source-identity and record checks; no PDF reading or model execution."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'research/instruction-obelics-acceptance-v1.json'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout


def identities(value):
    if isinstance(value, dict):
        if {'path', 'bytes', 'sha256'} <= value.keys():
            yield {k: value[k] for k in ['path', 'bytes', 'sha256']}
        for item in value.values():
            yield from identities(item)
    elif isinstance(value, list):
        for item in value:
            yield from identities(item)


def main():
    assert not REPORT.exists(), 'Preserve the accepted report.'
    manifests = [f'research/manifests/multimodal-instruction-obelics-{suffix}-v1.json'
                 for suffix in ['primary', 'supplement', 'code', 'code-extra', 'threshold']]
    ledger_path = 'research/reading/multimodal-instruction-obelics-v1-ledger.json'
    arithmetic_path = 'research/instruction-obelics-arithmetic-v1.json'
    ledger = read(ledger_path)
    inventory = {}
    for name in manifests + [ledger_path, arithmetic_path]:
        inventory[name] = identity(ROOT / name)
        for expected in identities(read(name)):
            actual = identity(ROOT / expected['path'])
            assert actual == expected, expected['path']
            if expected['path'] in inventory:
                assert inventory[expected['path']] == actual
            inventory[expected['path']] = actual
    pdf_entries = [entry for entry in ledger['entries'] if entry['kind'] == 'paper_pdf']
    assert len(pdf_entries) == 2
    for entry, pages in zip(pdf_entries, [20, 31]):
        seen = []
        for batch in entry['batches']:
            start, end = batch['physical_pages']
            assert batch['observation'] and batch['text_and_page_image_evidence']
            seen += list(range(start, end + 1))
        assert seen == list(range(1, pages + 1))
    for name, pages in zip(manifests[:2], [20, 31]):
        record = read(name)
        assert record['page_count'] == pages
        assert [item['page'] for item in record['texts']] == list(range(1, pages + 1))
        assert [item['page'] for item in record['images']] == list(range(1, pages + 1))
    code_entries = [entry for entry in ledger['entries'] if entry['kind'] == 'selected_source_file']
    assert len(code_entries) == 10
    assert sum(e['status'] == 'full_selected_file_read' for e in code_entries) == 9
    for entry in code_entries:
        count = len((ROOT / entry['identity']['path']).read_text(encoding='utf-8').splitlines())
        assert entry['line_count'] == count and entry['observation'] and entry['evidence']
        for start, end in entry['ranges']:
            assert 1 <= start <= end <= count
        if entry['status'] == 'full_selected_file_read':
            assert entry['ranges'] == [[1, count]]
    tree = read('.references/multimodal-instruction/obelics-code-v1/tree.json')
    lookup = {entry['path']: entry for entry in tree['tree']}
    assert tree['sha'] == 'c50923f346abda02aa35fb48872266ac5dc8d896' and not tree['truncated']
    source_count = 0
    for name in manifests[2:]:
        for record in read(name)['records']:
            path = record['identity']['path']
            raw = (ROOT / path).read_bytes()
            relative = path.split('/obelics-code-v1/', 1)[1]
            blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            assert record['git_blob_sha1'] == lookup[relative]['sha'] == blob
            assert len(raw) == lookup[relative]['size']
            source_count += 1
    assert source_count == 10
    assert len(ledger['enlarged_embedded_figures']['images']) == 6
    scripts = [f'research/{name}' for name in ['acquire-obelics-primary-v1.py', 'acquire-obelics-supplement-v1.py',
               'acquire-obelics-code-v1.py', 'acquire-obelics-threshold-v1.py',
               'record-obelics-reading-v1.py', 'check-obelics-adoption-v1.py']]
    for name in scripts:
        ast.parse((ROOT / name).read_text(encoding='utf-8'), filename=name)
        inventory[name] = identity(ROOT / name)
    links = []
    for name in ['research/reading/multimodal-instruction-obelics-v1.md',
                 'research/reading/multimodal-instruction-intake-design-v2.md']:
        path = ROOT / name
        for target in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
            if '://' not in target:
                assert (path.parent / target.split('#', 1)[0]).exists(), target
                links.append(dict(source=name, target=target))
    inherited = ['research/reading/multimodal-instruction-intake-design-v1.md',
                 'research/instruction-intake-acceptance-v1.json', 'research/instruction-datawhale-probe-v1/report.json']
    for name in inherited:
        assert (ROOT / name).read_bytes() == git('show', f'HEAD:{name}')
    assert not git('diff', 'HEAD', '--', 'docs', 'labs').strip()
    assert not (ROOT / 'docs/zh-cn/course/16-multimodal/multimodal-instruction-data.md').exists()
    assert not (ROOT / 'labs/102-multimodal-instruction').exists()
    snapshots = [entry['identity']['path'] for entry in ledger['entries']]
    ignored = git('check-ignore', '--', *snapshots).decode('utf-8').splitlines()
    assert len(ignored) == len(snapshots)
    assert not git('ls-files', '--', '.references/multimodal-instruction/obelics-*').strip()
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='passed_selected_source_record_checks',
                  base_commit=git('rev-parse', 'HEAD').decode().strip(),
                  checks=dict(manifest_and_ledger_identity_match=True, pdf_page_coverage=[20, 31],
                              selected_source_files=10, whole_selected_files=9, partial_selected_files=1,
                              selected_git_blobs_verified=source_count, detail_images=6,
                              python_ast_only=len(scripts), local_links_resolved=len(links),
                              inherited_records_byte_unchanged=inherited, docs_labs_tracked_changes=False,
                              chapter_and_lab_still_absent=True, referenced_snapshots_ignored=len(ignored)),
                  identities=list(inventory.values()), local_links=links,
                  limits='Identity, coverage consistency and syntax checks do not automate reading, independently review content, run upstream source, reproduce training, or accept the chapter/site.',
                  actual_work='Manual paper and selected-source reading plus bounded arithmetic; no model forward/GPU/API.')
    REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(report=identity(REPORT), checks=result['checks'], identities=len(inventory)), ensure_ascii=True))


if __name__ == '__main__':
    main()
