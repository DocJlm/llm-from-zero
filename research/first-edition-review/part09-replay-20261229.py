"""Run the pinned ninth-part reader ZIP through the original harness without overwriting its receipt."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys

SELF=Path(__file__).resolve()
HERE=SELF.parent
ROOT=HERE.parents[1]
OUT=SELF.with_suffix('.json')
REV='3aedd9a12c63faab06067e09e40bfebf0b02127e'
ZIP='docs/public/labs/architecture-experiments/architecture-experiments.zip'
LABS=[41,43,44,49,50,51,52]
SOURCES={'part09-bundle.json':'f8187c2768190d9053482b5a76f3dbc8342dfed60c8f55f87e5c844f52b6785e',
         'part09-archives.py':'43c7c63a490d31e03888e939fb87e46f755592c0ede15fa0745b98473f6c9f3a',
         'part09-archives.json':'2a678c47195e7850e1b900d56c15589aa456adc805d428b7aa4b237e4e94766d'}


def sha(data):
    return sha256(data).hexdigest()


def pinned(name):
    return subprocess.check_output(['git','show',REV+':'+name],cwd=ROOT)


def inputs():
    for name,key in SOURCES.items():
        assert sha(pinned('research/first-edition-review/'+name))==key
        assert sha((HERE/name).read_bytes())==key
    old=json.loads((HERE/'part09-archives.json').read_bytes())
    assert old['archive_sha256']==sha(pinned(ZIP))==json.loads((HERE/'part09-bundle.json').read_bytes())['sha256']
    return old


def compare(current,old):
    assert current['python']==old['python']=='3.12.10'
    assert current['historical_moe']==old['historical_moe']
    assert current['archive_sha256']==old['archive_sha256']
    assert [r['number'] for r in current['labs']]==LABS
    rows=[]
    for row,ref in zip(current['labs'],old['labs'],strict=True):
        n=row['number']
        if n==52:
            assert row['timing']['archive']==ref['timing']['archive']
            assert row['timing']['fresh']>0
            # The original harness compares the whole reports after removing just check_seconds.
            assert dict(row,timing=ref['timing'],fresh_sha256=ref['fresh_sha256'])==ref
        else:
            assert row==ref and row['reference_sha256']==row['fresh_sha256']
        count=row['checks']
        rows.append(dict(lab=n,checks=count.get('unittest',count.get('checks',count.get('check_count'))),
                         saved=row['reference_sha256'],fresh=row['fresh_sha256'],
                         timing=row['timing'],verification=sha(json.dumps(row['fresh_verification'],sort_keys=True).encode())))
    assert [r['checks'] for r in rows]==[22,31,31,34,19,154,None]
    return rows


def run(old,archive):
    if sys.version_info[:3]!=(3,12,10):
        raise ValueError('Use the reference Python 3.12.10 interpreter for this replay')
    with TemporaryDirectory(prefix='ninth-reader-') as name:
        folder=Path(name)
        if archive is None:
            archive=folder/'architecture-experiments.zip'
            archive.write_bytes(pinned(ZIP))
        assert sha(archive.read_bytes())==old['archive_sha256']
        for file in ('part09-archives.py','part09-bundle.json'):
            (folder/file).write_bytes((HERE/file).read_bytes())
        cmd=[sys.executable,'-B','-X','utf8',str(folder/'part09-archives.py'),str(archive.resolve(strict=True))]
        env=dict(os.environ,TEMP=name,TMP=name,TMPDIR=name,PYTHONDONTWRITEBYTECODE='1')
        subprocess.run(cmd,check=True,cwd=folder,env=env)
        result=json.loads((folder/'part09-archives.json').read_bytes())
        rows=compare(result,old)
    assert not folder.exists()
    data=dict(commit=REV,archive=ZIP,sha256=old['archive_sha256'],driver=sha(SELF.read_bytes()),
              sources=SOURCES,python=result['python'],rows=rows,historicalMoeMatched=True,released=True)
    with OUT.open('x',encoding='utf8',newline='\n') as f:
        f.write(json.dumps(data,indent=2,ensure_ascii=False)+'\n')


def verify(old):
    report=json.loads(OUT.read_bytes())
    assert report['released'] and report['historicalMoeMatched']
    assert report['python']==old['python'] and report['commit']==REV
    assert report['archive']==ZIP and report['sha256']==old['archive_sha256']
    assert report['sources']==SOURCES and report['driver']==sha(SELF.read_bytes())
    expected=compare(old,old)
    for fresh,ref in zip(report['rows'],expected,strict=True):
        if ref['lab']==52:
            assert fresh['timing']['archive']==ref['timing']['archive'] and fresh['timing']['fresh']>0
            assert len(bytes.fromhex(fresh['fresh']))==32
            fresh=dict(fresh,timing=ref['timing'],fresh=ref['fresh'])
        assert fresh==ref
    print('Receipt checked',LABS,old['archive_sha256'],flush=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    parser=ArgumentParser()
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--archive',type=Path)
    args=parser.parse_args()
    baseline=inputs()
    if args.run:
        if OUT.exists(): raise FileExistsError('Preserve the existing receipt and replay in a separate checkout')
        run(baseline,args.archive)
    verify(baseline)
