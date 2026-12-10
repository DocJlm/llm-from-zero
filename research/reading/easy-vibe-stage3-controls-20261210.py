"""Verify the recorded reading scope and run two offline counterexamples."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from easy_vibe_backend_map import INDEX, MANIFEST, ROOT

FILE = Path(__file__)
BOOK = ROOT / '.references/datawhalechina/easy-vibe'


def checked_text(path):
    raw = (BOOK / path).read_bytes()
    entry = INDEX[path]
    assert len(raw) == entry['bytes'] and sha256(raw).hexdigest() == entry['sha256']
    assert sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == entry['blob_sha']
    return raw.decode('utf-8-sig').splitlines()


def selected_digest(lines, numbers):
    assert numbers == sorted(set(numbers)) and all(1 <= n <= len(lines) and lines[n-1].strip() for n in numbers)
    return sha256('\n'.join(lines[n-1] for n in numbers).encode()).hexdigest()


def check_notes():
    notes = [json.loads(s) for s in FILE.with_suffix('.jsonl').read_text('utf8').splitlines()]
    assert len(notes) == len({r['path'] for r in notes}) == 17
    for r in notes:
        assert r['repository'] == MANIFEST['repository'] and r['commit'] == MANIFEST['commit']
        source, target = r['canonical_path'], r['path']
        assert source.split('/',2)[2] == target.split('/',2)[2]
        assert r['status'] == 'duplicate' and r['type'] == 'localized_translation'
        assert INDEX[source]['blob_sha'] == r['canonical_blob_sha']
        assert INDEX[target]['blob_sha'] == r['blob_sha'] and INDEX[target]['bytes'] == r['bytes']
        assert selected_digest(checked_text(source),r['canonical_selected']) == r['canonical_selected_sha256']
        assert selected_digest(checked_text(target),r['reviewed_nonempty']) == r['selected_sha256']
        assert set(r['observation_lines']) <= set(r['reviewed_nonempty']) and r['observation']
        file, line = r['canonical_reading'].rsplit('#L',1)
        earlier = json.loads((ROOT/file).read_text('utf-8-sig').splitlines()[int(line)-1])
        assert earlier['commit'] == r['commit'] and earlier['path'] == source and earlier['status'] == 'full_text_read'
    return notes


def duplicate_names(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError('duplicate name: ' + name)
        result[name] = value
    return result


def parse_examples(notes):
    rows = []
    for r in notes:
        if '/mcp/' not in r['path']:
            continue
        # Use only bytes between the known JSON fences. Never read process credentials.
        for path, start, stop in [(r['canonical_path'],357,364),(r['path'],360,367)]:
            if any(row['path'] == path for row in rows):
                continue
            lines = checked_text(path)
            assert lines[start-1] == '```json' and lines[stop-1] == '```'
            sample = '\n'.join(lines[start:stop-1])
            try:
                parsed = json.loads(sample)
            except json.JSONDecodeError as exc:
                result = dict(default='syntax_error',line_in_file=start+exc.lineno)
            else:
                assert list(parsed['env']) == ['GITHUB_TOKEN']
                assert parsed['env']['GITHUB_TOKEN'] == 'ghp_abc123'
                try:
                    json.loads(sample,object_pairs_hook=duplicate_names)
                except ValueError as exc:
                    assert str(exc) == 'duplicate name: GITHUB_TOKEN'
                else:
                    raise AssertionError('duplicate name should be detected')
                result = dict(default='last_value_retained',reject_duplicates='duplicate name: GITHUB_TOKEN')
            assert result['default'] == ('syntax_error' if '/zh-cn/' in path else 'last_value_retained')
            rows.append(dict(path=path,lines=[start+1,stop-1],**result))
    return rows


def history_example():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        def git(*args, check=True):
            return subprocess.run(['git','-c','user.name=Example','-c','user.email=example@invalid.test',
                                   '-c','commit.gpgSign=false','-c','core.autocrlf=false',*args],
                                  cwd=root,capture_output=True,check=check)
        git('init','--quiet')
        path = root/'state.txt'
        def commit(value):
            path.write_bytes((value+'\n').encode())
            git('add','--','state.txt')
            git('commit','--quiet','-m','Record '+value)
        values = ['A','B','C','B','D','A']
        commit(values[0])
        short = git('diff','HEAD~5','--','state.txt',check=False)
        assert short.returncode != 0 and not short.stdout
        changed = []
        for value in values[1:]:
            commit(value)
            pair = git('diff','--name-only','HEAD^','HEAD','--','state.txt')
            assert pair.stdout.splitlines() == [b'state.txt']
            changed.append(True)
        clean = git('diff','HEAD~5','--','state.txt')
        path.write_bytes(b'pending\n')
        dirty = git('diff','HEAD~5','--','state.txt')
        committed = git('diff','HEAD~5','HEAD','--','state.txt')
        assert not clean.stdout and dirty.stdout and not committed.stdout
        return dict(values=values,adjacent_changed=changed,shallow_history_exit=short.returncode,
                    shallow_history_stdout_lines=len(short.stdout.splitlines()),clean_diff_lines=0,
                    dirty_diff_lines=len(dirty.stdout.splitlines()),committed_endpoints_lines=0)


if __name__=='__main__':
    assert __debug__
    notes = check_notes()
    result = dict(notes_sha256=sha256(FILE.with_suffix('.jsonl').read_bytes()).hexdigest(),
                  paths=len(notes),parser=parse_examples(notes),history=history_example(),
                  scope='读取上游文件里的 JSON 片段，在临时 Git 仓库检查历史比较。语义判断和阅读观察见逐行台账。')
    target = FILE.with_suffix('.json')
    if sys.argv[1:]==['--write']:
        target.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert not sys.argv[1:] and result == json.loads(target.read_bytes())
    print(result['paths'], len(result['parser']), result['history'])
