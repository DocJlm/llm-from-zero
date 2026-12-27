"""Recheck the four-row exercise from the updated ZIP, without replacing the earlier proof."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import sys

old=import_module('zero-recall-20261227')
SELF=Path(__file__).resolve()


def check(update):
    index=old.read(old.ROOT/'docs/.vitepress/application-versions.json')
    row,=[item for item in index if item['path']==old.ZIP]
    previous=old.read(old.PROGRAM.with_suffix('.json'))
    assert row['previous']==old.PIN==previous['sha256']
    target=old.PUBLIC/old.ZIP
    assert old.DIGEST[old.ZIP]==old.checksum(target)==row['current']
    assert old.checksum(old.PROGRAM)==previous['program']
    ui=old.UI
    original=ui.read_bytes().replace(row['current'].encode(),old.PIN.encode())
    assert old.digest(original)==previous['example']['ui']
    with TemporaryDirectory(prefix='四题 92 ') as name:
        parent=Path(name)
        root=parent/'application-retrieval'
        with ZipFile(target) as z:
            assert len(z.namelist())==len(set(z.namelist()))==1238
            assert all((parent/p).resolve().is_relative_to(root) for p in z.namelist())
            z.extractall(parent)
        before={p.relative_to(root):old.checksum(p) for p in root.rglob('*') if p.is_file()}
        history=old.compare_archive(root)
        assert history==previous['lineage']
        fresh,replay=old.exercise(root)
        assert replay==previous['replay']
        old.UI=parent/'recall-denominator.json'
        old.PIN=row['current']
        data=old.derive(root,fresh)
        assert data['mathCases']==previous['example']['mathCases']
        assert data['expected']==previous['example']['expected'] and len(data['expected'])==64
        wanted=original.replace(row['previous'].encode(),row['current'].encode())
        assert old.UI.read_bytes()==wanted
        assert all(old.checksum(root/path)==h for path,h in before.items())
        if update:
            ui.write_bytes(wanted)
        assert ui.read_bytes()==wanted
    assert not parent.exists()
    return dict(archive=row,oldUI=previous['example']['ui'],currentUI=data['ui'],replay=replay,
                sameCases=64,mathCases=data['mathCases'],originals=len(before),released=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    result=check(sys.argv[1:]==['--write'])
    if not SELF.with_suffix('.json').exists():
        old.save(SELF.with_suffix('.json'),result)
    assert old.read(SELF.with_suffix('.json'))==result
    print(result['sameCases'],result['replay'])
