"""Remove the three retired Lab106 bundles and their 29 clips from a temporary history view.
Only the new temporary bare repository receives objects. No refs, remotes or config change in the input.
"""
from collections import Counter
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha1, sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse
import json
import os
import subprocess
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = '7785c6a8b8bb9dc0a4a54beb8a9dc07b2585b6be'
PREFIX = 'docs/public/labs/'
MEDIA = PREFIX + 'generated-speech/'
ZIP = PREFIX + 'speech-generation/speech-generation.zip'
CURRENT = 'd6bce1f525d6409d7f4c17a96618843017d518725abaea85b5069e94528d8ba2'
ZERO = '0' * 40


def git(repo, *args, env=None, data=None):
    return subprocess.check_output(['git','--no-replace-objects',*args], cwd=repo, input=data, env=env)


def hashed(kind, raw):
    payload = kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw
    return sha1(payload).hexdigest(), payload


@contextmanager
def batch(source):
    with subprocess.Popen(['git','--no-replace-objects','cat-file','--batch'], cwd=source,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as cat:
        def fetch(oid, kind):
            cat.stdin.write(oid.encode() + b'\n')
            cat.stdin.flush()
            key, typ, size = cat.stdout.readline().split()
            assert key.decode() == oid and typ.decode() == kind
            data = cat.stdout.read(int(size))
            assert cat.stdout.read(1) == b'\n' and hashed(kind, data)[0] == oid
            return data
        yield fetch
        cat.stdin.close()
        assert cat.wait() == 0


def tree_entries(raw):
    pos = 0
    while pos < len(raw):
        end = raw.index(b'\0', pos)
        mode, name = raw[pos:end].split(b' ', 1)
        oid = raw[end+1:end+21]
        assert len(oid) == 20
        yield mode, name, oid.hex()
        pos = end + 21


def paths(raw):
    return {line.decode() for line in raw.splitlines()}


def view(source, tip, dest):
    assert not dest.exists() and dest.parent.resolve() == dest.parent
    assert not any(os.environ.get(k) for k in ('GIT_DIR', 'GIT_WORK_TREE','GIT_OBJECT_DIRECTORY',
                                               'GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_INDEX_FILE'))
    assert git(source,'rev-parse','--is-shallow-repository').strip() == b'false'
    assert git(source,'rev-parse','--verify',tip+'^{commit}').decode().strip() == tip
    assert git(source,'rev-list','--count','--min-parents=2',tip).strip() == b'0'
    commits = git(source, 'rev-list', '--reverse', tip).decode().splitlines()
    assert commits[-1] == tip
    obj = git(source,'rev-parse','--path-format=absolute','--git-path','objects').decode().strip()
    dest.mkdir()
    git(dest,'init','-q','--bare','--initial-branch=candidate')
    env = dict(os.environ, GIT_ALTERNATE_OBJECT_DIRECTORIES=str(Path(obj).resolve()))
    # The alternative is scoped to readers in this process, never configured on either repository.
    keep = dest/'objects'
    def target(*args):
        return git(dest, *args, env=env)
    def emit(kind, data):
        key, payload = hashed(kind, data)
        path = keep/key[:2]/key[2:]
        path.parent.mkdir(exist_ok=True)
        with path.open('xb') as f:
            f.write(zlib.compress(payload, 1))
        return key

    record = json.loads(git(source, 'show', tip+':research/first-edition-review/part16-voice-record/lesson.json'))
    sounds = {MEDIA+v['file']:v['file_sha256'] for s in record['samples'] for v in s['variants'] if 'file' in v}
    assert len(sounds) == len(set(sounds.values())) == 29
    changed, banned, versions, kept = {}, {}, {}, set()
    counts = Counter()
    commits_new = []
    prefixes = {'docs/', 'docs/public/', PREFIX, MEDIA, PREFIX+'speech-generation/'}
    with batch(source) as fetch:
        @lru_cache(None)
        def inspect(path, oid):
            raw = fetch(oid, 'blob')
            digest = sha256(raw).hexdigest()
            if path == ZIP:
                with ZipFile(BytesIO(raw)) as z:
                    assert z.testzip() is None
                    matches = {n.split('/',1)[1]:sha256(z.read(n)).hexdigest()
                               for n in z.namelist() if n.lower().endswith('.flac')}
                    if digest == CURRENT:
                        assert not matches and len(z.namelist()) == 118
                        kept.add(oid)
                        return False
                    assert matches == sounds, 'unrecognized previous package'
                    versions[oid] = digest
            else:
                assert sounds[path] == digest
            banned[oid] = path
            return True

        @lru_cache(None)
        def rewrite(key, base):
            result = bytearray()
            missing = []
            for mode, name, oid in tree_entries(fetch(key, 'tree')):
                path = base + name.decode('utf8')
                if mode == b'40000' and path + '/' in prefixes:
                    oid, gone = rewrite(oid, path + '/')
                    missing.extend(gone)
                    if not oid:
                        continue
                elif path in sounds or path == ZIP:
                    if inspect(path, oid):
                        missing.append(oid)
                        continue
                elif base == MEDIA:
                    assert name == b'CREDITS.txt'
                result.extend(mode + b' ' + name + b'\0' + bytes.fromhex(oid))
            if not missing:
                return key, ()
            new = None
            if result:
                next_key = hashed('tree', result)[0]
                if not (keep/next_key[:2]/next_key[2:]).exists():
                    assert emit('tree', result) == next_key
                new = next_key
            changed[key] = new
            return new, tuple(missing)

        for index, rev in enumerate(commits):
            raw = fetch(rev, 'commit')
            head, body = raw.split(b'\n\n', 1)
            lines = head.splitlines()
            assert lines[0].startswith(b'tree ') and not any(b'gpgsig' in s for s in lines)
            root = lines[0][5:].decode()
            transformed, missing = rewrite(root, '')
            counts.update(missing)
            if index:
                assert lines[1].decode() == 'parent ' + commits[index-1]
                lines[1] = ('parent ' + commits_new[-1]).encode()
            lines[0] = ('tree ' + transformed).encode()
            update = b'\n'.join(lines) + b'\n\n' + body
            commits_new.append(emit('commit', update) if update != raw else rev)
    assert set(banned.values()) == set(sounds) | {ZIP}
    assert not missing and transformed == root and len(kept) == 1
    assert len(versions) == 3 and len(banned) == 32
    assert set(counts) == set(banned)
    new_tip = commits_new[-1]
    target('update-ref','refs/heads/candidate',new_tip,ZERO)
    assert target('rev-list','--reverse',new_tip).decode().splitlines() == commits_new
    assert target('rev-parse',new_tip+'^{tree}').decode().strip() == root
    args = ('rev-list','--objects','--no-object-names','--filter=object:type=blob')
    before = paths(git(source,*args,tip)) - set(commits)
    after = paths(target(*args,new_tip)) - set(commits_new)
    assert before - after == set(banned) and after <= before and kept <= after
    expected = sorted(after)
    verified = target('rev-list','--objects','--no-object-names',new_tip)
    assert not paths(verified).intersection(banned)
    target('fsck','--connectivity-only','--no-dangling',new_tip)
    assert not git(dest, 'remote') and not (dest/'objects/info/alternates').exists()
    return dict(source=tip, candidate=new_tip, tree=root, commits=len(commits), rewrittenTrees=len(changed),
                originalBlobs=len(before), retainedBlobs=len(after), removed=len(banned), current=next(iter(kept)),
                reachable=sha256(('\n'.join(expected)+'\n').encode()).hexdigest(),
                occurrences=dict(sorted(counts.items())), excluded=dict(sorted(banned.items())),
                retiredArchives=versions, temporaryView=True, independentCopy=False, uploaded=False)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=ROOT)
    p.add_argument('--tip', default=SOURCE)
    args = p.parse_args()
    with TemporaryDirectory() as work:
        result = view(args.source.resolve(strict=True), args.tip, Path(work).resolve()/'candidate.git')
    assert not Path(work).exists()
    print(json.dumps(result, sort_keys=True, indent=2))
