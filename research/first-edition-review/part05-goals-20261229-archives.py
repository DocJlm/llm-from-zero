"""Compare sparse and complete notice generation. Use unmodified reader tests, then release temporary ZIPs."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
DRIVER='scripts/experiment-notices.py'
TESTS=['tests/experiment-notices.test.mjs','tests/zip-sizes.test.mjs']


def source_bytes(name):
    path=ROOT/name
    if path.is_file():
        return path.read_bytes()
    assert subprocess.check_output(['git','ls-files','-t','--',name],cwd=ROOT).decode().strip()=='S '+name
    return subprocess.check_output(['git','show',':'+name],cwd=ROOT)


def run():
    names=['LICENSE.md','THIRD_PARTY_NOTICES.md',DRIVER,*TESTS,'scripts/pages-downloads.json','scripts/stage-pages.mjs',
           'docs/.vitepress/notice-versions.json','docs/.vitepress/zip-sizes.json','docs/.vitepress/zip-sizes.mjs',
           'docs/.vitepress/search-markdown.mjs','docs/public/labs/archive-checksums.txt',
           *['docs/public/notices/'+s+'.txt' for s in ('experiment-packages','THIRD_PARTY_NOTICES','BOOK-LICENSE')]]
    names.extend('research/first-edition-review/package-companions-20261228-'+part
                 for part in ('runs.py','runs.json','site.js','site.py','site.json'))
    for version in json.loads((ROOT/'docs/.vitepress/notice-versions.json').read_bytes()):
        if not version['path'].startswith('labs/156-'):
            names.append('docs/public/'+str(Path(version['path']).with_name('SHA256SUMS.txt').as_posix()))
    source={n:sha256(source_bytes(n)).hexdigest() for n in names}
    files=[k for k in subprocess.check_output(['git','ls-files','-z','--','docs/public/labs'],cwd=ROOT).split(b'\0')
           if k.endswith(b'.zip')]
    with TemporaryDirectory(dir=ROOT,prefix='archive-compare-') as tmp:
        home=Path(tmp)
        for name in names:
            p=home/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(source_bytes(name))
        cmd=[sys.executable,'-B','-X','utf8',DRIVER]
        subprocess.run(cmd+['--git-archives','--report',str(home/'index.json')],cwd=ROOT,check=True,timeout=650)
        subprocess.run(['git','checkout-index','--ignore-skip-worktree-bits','--prefix='+home.name+'/','--stdin','-z'],
                       cwd=ROOT,input=b'\0'.join(files)+b'\0',check=True,timeout=600)
        subprocess.run(cmd+['--report','ordinary.json'],cwd=home,check=True,timeout=650)
        full=json.loads((home/'ordinary.json').read_bytes())
        assert json.loads((home/'index.json').read_bytes())==full
        assert len(full['active'])+len(full['history'])==len(files)
        p=subprocess.run(['node','--test','--test-reporter=spec',*TESTS],cwd=home,
                         encoding='utf8',capture_output=True,timeout=120)
        if p.returncode:
            raise RuntimeError((p.stdout+p.stderr)[-1750:])
        print(p.stdout[-270:])
        total=int(re.search(r'pass (\d+)',p.stdout)[1])
        assert total>0 and 'fail 0' in p.stdout and 'skipped 0' in p.stdout
        assert all(sha256(source_bytes(n)).hexdigest()==v for n,v in source.items())
        row=dict(inputs=source,active=len(full['active']),history=len(full['history']),sameNotices=True,
                 tests=total,archiveBytes=sum((home/k.decode()).stat().st_size for k in files))
    assert not home.exists()
    return dict(**row,released=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    data=run()
    print(data['active'],data['history'],data['tests'],data['archiveBytes'],data['released'])
    if '--record' in sys.argv:
        SELF.with_suffix('.json').write_bytes((json.dumps(data,indent=2)+'\n').encode())
