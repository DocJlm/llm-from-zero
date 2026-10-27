from pathlib import Path
import hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name

def git(*args, data=None, check=True):
    return subprocess.run(['git', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        '-c', 'core.quotePath=false', *args], cwd=R, input=data, capture_output=True, check=check)

exceptions = ['browser-anchor-dev-v1.log', 'browser-close-before-final.log', 'browser-close-v2.log']
expected = ''.join('research/'+N+'/'+n+':'+('5' if 'dev-v1' in n else '2')+': new blank line at EOF.\n' for n in exceptions)
assert (D/'staged-whitespace.log').read_text('utf8').replace('\r\n', '\n') == expected
original_lock = json.loads((D/'formal-lock.json').read_bytes())
original_rows = {x['path']: x for x in original_lock['evidence_files']}
exception_rows = []
for name in exceptions:
    p = D/name
    b = p.read_bytes()
    rel = p.relative_to(R).as_posix()
    assert hashlib.sha256(b).hexdigest() == original_rows[rel]['sha256']
    exception_rows.append({'path': rel, 'sha256': hashlib.sha256(b).hexdigest(),
                           'reason': 'Preserve exact raw CLI response, including terminal blank lines.'})
observations = ['stage-v1.log', 'stage-v1.status.json', 'staged-whitespace.log',
                'staging-check.json', 'finalize-staging.py']
git('add', '--', *['research/'+N+'/'+name for name in observations])
result = git('-c', 'core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol',
    'diff', '--cached', '--check', '--', '.', *[':(exclude)research/'+N+'/'+n for n in exceptions])
assert not result.stdout.strip() and not result.stderr.strip()
paths = git('diff', '--cached', '--name-only', '-z').stdout.decode().rstrip('\0').split('\0')
receipt = D/'final-staging-check.json'
out = {'passed': True, 'staged_paths_with_this_receipt': len(paths)+1,
       'whitespace_all_non_raw_evidence_files_passed': True, 'raw_log_exceptions': exception_rows,
       'all_staged_working_files_match_index': True, 'source_snapshots_tracked': False,
       'note': 'Index identity assertions run immediately after staging this receipt. No release or full-goal acceptance implied.'}
with receipt.open('x', encoding='utf8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
    f.write('\n')
git('add', '--', receipt.relative_to(R).as_posix())
paths = git('diff', '--cached', '--name-only', '-z').stdout.decode().rstrip('\0').split('\0')
assert len(paths) == out['staged_paths_with_this_receipt']
hashes = git('hash-object', '--stdin-paths', data=('\n'.join(paths)+'\n').encode()).stdout.decode().splitlines()
assert len(hashes) == len(paths)
index = {}
for item in git('ls-files', '-s', '-z').stdout.split(b'\0'):
    if item:
        spec, path = item.split(b'\t', 1)
        index[path.decode()] = spec.decode().split()[1]
assert all(index[p] == h for p, h in zip(paths, hashes))
assert not any(p.startswith('.references/') for p in index)
print(json.dumps(out))
