"""Record fixed source identities and explicit reading scopes; execute no upstream code."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / '.references/dare-primary/code'
COMMIT = '6d49ad96fd69c92013654b837041b868aa806564'
FULL = {'README.md', 'model_merging_methods/mask_weights_utils.py',
        'model_merging_methods/task_vector.py', 'merge_llms_instruct_math_code.py',
        'merge_plms_glue.py', 'utils/utils.py', 'utils/glue_data_loader.py',
        'utils/customized_trainers.py'}
PARTIAL = {'model_merging_methods/merging_methods.py': [[1,81],[371,641]],
           'inference_llms_instruct_math_code.py': [[1,148]]}


def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args])


def main():
    assert git('rev-parse', 'HEAD').decode().strip() == COMMIT
    names = git('ls-tree', '-r', '--name-only', COMMIT).decode().splitlines()
    records = []
    for name in names:
        if not (name.endswith('.py') or name == 'README.md'):
            continue
        p = REPO/name
        raw = p.read_bytes()
        canonical = git('show', f'{COMMIT}:{name}')
        assert raw.replace(b'\r\n', b'\n') == canonical.replace(b'\r\n', b'\n')
        blob = hashlib.sha1(b'blob '+str(len(canonical)).encode()+b'\0'+canonical).hexdigest()
        assert blob == git('rev-parse', f'{COMMIT}:{name}').decode().strip()
        lines = len(raw.decode('utf8').splitlines())
        scope = [[1,lines]] if name in FULL else PARTIAL.get(name, [])
        # Clamp the explicit tail range to the actual final line, recording what exists.
        scope = [[a,min(b,lines)] for a,b in scope]
        records.append({'path': p.relative_to(ROOT).as_posix(), 'bytes': len(raw),
                        'sha256': hashlib.sha256(raw).hexdigest(), 'git_blob_sha1': blob,
                        'canonical_sha256': hashlib.sha256(canonical).hexdigest(),
                        'lines': lines, 'read_ranges': scope,
                        'reading_status': 'full' if name in FULL else ('partial' if scope else 'acquired_not_read')})
    out = {'schema': 'dare-primary-code-v1', 'date': '2026-09-20',
           'url': git('remote','get-url','origin').decode().strip(), 'commit': COMMIT,
           'commit_date': git('show','-s','--format=%cI',COMMIT).decode().strip(),
           'scope': 'Static source reading only. Fisher/RegMean body not read in full. No upstream execution or model download.',
           'tracked_paths': names, 'license_files_found': [n for n in names if 'license' in n.lower() or 'copying' in n.lower()],
           'sources': records,
           'summary': {'full_files': len(FULL), 'partial_files': len(PARTIAL),
                       'read_lines': sum(b-a+1 for r in records for a,b in r['read_ranges'])}}
    dest = ROOT/'research/manifests/dare-primary-code.json'
    with dest.open('x',encoding='utf8',newline='\n') as f:
        json.dump(out,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print(json.dumps({'summary':out['summary'],'sources':len(records),'license':out['license_files_found']},ensure_ascii=False))


if __name__ == '__main__':
    main()
