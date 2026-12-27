"""Reconstruct the previously extracted paths and lengths without extracting a ZIP."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import subprocess
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
OLD='3d27a72fa065a399a0745c389a3d16949f45bfef'
NEW='611b021a6ad86919a4c40a58770977721f0a1256'
ORIGIN='eba7d4c996b84fa71c23f0fab02a7fc504dc8fdd'


def git(*cmd):
    return subprocess.check_output(['git',*cmd],cwd=ROOT)


def inspect():
    saved=json.loads(SELF.with_suffix('.json').read_text('utf8'))
    assert saved['revision']==ORIGIN and saved['root']=='gate-restart-20261213'
    ids={'probe-plus':OLD,'probe-torch':OLD,'reader':NEW,'corrected':NEW}
    for commit in (OLD,NEW):
        git('merge-base','--is-ancestor',commit,ORIGIN)
    files=set()
    total=0
    entries=saved['archives']
    assert len(entries)==28
    sources={}
    for row in entries:
        folder=row['folder']
        commit=row['commit']
        assert ids[folder]==commit and row['number'] in ('122','139','140','141','149','150','198')
        name=row['path']
        assert name.startswith('docs/public/labs/') and name.endswith('.zip')
        ref=commit+':'+name
        if ref not in sources:
            sources[ref]=git('show',ref)
        raw=sources[ref]
        assert sha256(raw).hexdigest()==row['sha256'] and len(raw)==row['zipBytes']
        prefix=PurePosixPath(folder)/row['number']
        archive=prefix.with_suffix('.zip')
        assert archive not in files
        files.add(archive)
        total+=len(raw)
        with ZipFile(BytesIO(raw)) as z:
            assert not z.testzip()
            eligible=[item for item in z.infolist() if not item.is_dir()]
            omitted=set(row['kept'])
            assert len({item.filename for item in eligible})==len(eligible)
            assert omitted<={item.filename for item in eligible}
            accounted=0
            for item in eligible:
                path=prefix/item.filename
                assert path.is_relative_to(prefix) and '..' not in path.parts
                if item.filename in omitted:
                    continue
                assert path not in files
                files.add(path)
                accounted+=item.file_size
            assert accounted==row['memberBytes'] and len(eligible)-len(omitted)==row['members']
            total+=accounted
    assert len(files)==saved['files'] and total==saved['bytes']
    print(len(files),total,len(sources))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    inspect()
