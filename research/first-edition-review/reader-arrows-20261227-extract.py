"""Try the longest portable archive on this Windows host. Do not publish or retain its contents."""
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory, gettempdir
from zipfile import ZipFile

from part17_reader_zip import digest, write, read

SELF=Path(__file__).resolve()
reader=import_module('reader-arrows-20261227-reader')
paths=import_module('reader-arrows-20261227-files')
NAME='labs/application-retrieval/application-retrieval.zip'
COMMAND="""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$expanded=Get-Command -Name Expand-Archive -Module Microsoft.PowerShell.Archive
if(Test-Path -LiteralPath $env:BOOK_EXTRACT_DEST){throw 'destination exists'}
$status='ok'
try {
  Microsoft.PowerShell.Archive\\Expand-Archive -LiteralPath $env:BOOK_EXTRACT_ZIP -DestinationPath $env:BOOK_EXTRACT_DEST
} catch {
  $status=$_.Exception.GetType().FullName
}
[ordered]@{shell=$PSVersionTable.PSVersion.ToString()
module=$expanded.Module.Version.ToString()
result=$status} | ConvertTo-Json -Compress
"""


def selftest():
    cases=['../a','/root','AUX.txt','lpt1.json','x.','x:foo','con/any','C:\\work']
    tests=[[s] for s in cases]+[['x','x/y'],['data','DATA'],['a/é','a/e\u0301'],['a/x','A/y'],['a/z','a/z']]
    for bad in tests:
        try:
            paths.audit((p,(1,'x')) for p in bad)
        except AssertionError:
            continue
        raise ValueError('accepted: '+repr(bad))
    ok=paths.audit((p,(1,'x')) for p in ['汉字/x','汉字/y','folder/AUX2.py'])[0]
    assert ok['files']==3
    return len(tests)


def attempt(shell,package,expected,suffix):
    base=Path(gettempdir()).resolve(strict=True)
    with TemporaryDirectory(prefix='bk-',dir=base) as tmp:
        place=Path(tmp)
        assert place.parent==base and place.resolve(strict=True)==place
        dest=place/suffix
        assert not dest.exists() and dest.resolve().is_relative_to(place)
        command=[shell,'-NoLogo','-NoProfile','-NonInteractive','-Command',COMMAND]
        proc=subprocess.run(command,cwd=place,capture_output=True,timeout=160,check=True,
                        env=dict(os.environ,BOOK_EXTRACT_ZIP=str(package),BOOK_EXTRACT_DEST=str(dest)))
        meta=json.loads(proc.stdout)
        actual={}
        for entry in dest.rglob('*'):
            assert entry.resolve(strict=True).is_relative_to(place) and not entry.is_symlink()
            if entry.is_file():
                key=entry.relative_to(dest).as_posix()
                assert key in expected and key not in actual
                actual[key]=digest(entry)
        assert all(expected[k]==v for k,v in actual.items())
        ok=(actual==expected and meta['result']=='ok')
        prefix=paths.units(str(dest))+1
        result=dict(shell=meta,units=prefix,maximum=prefix+max(map(paths.units,expected)),checked=len(actual),
                    expected=len(expected),complete=ok,extra=0)
    assert not place.exists()
    return result


def run(work):
    site,record,receipt=reader.locate(work)
    prior=read(work/'sizes.json')
    assert prior['source']==record['source'] and prior['program']==digest(Path(paths.__file__))
    assert prior['top']['units'][NAME]==max(prior['top']['units'].values())
    manifest=read(site/'manifest.json')
    moves={r['path']:r['name'] for r in manifest['release']}
    package=site/'release'/moves[NAME] if NAME in moves else site/'pages'/NAME
    value=digest(package)
    assert value+'  '+NAME in (site/'pages/labs/archive-checksums.txt').read_text('utf8').splitlines()
    checks=selftest()
    shell=shutil.which('pwsh')
    assert os.name=='nt' and shell
    with ZipFile(package) as z:
        assert all(not i.is_dir() and (i.external_attr>>16)&0o170000!=0o120000 for i in z.infolist())
        entries,_=paths.audit((i.filename,(i.file_size,None)) for i in z.infolist())
        expected={i.filename:sha256(z.read(i)).hexdigest() for i in z.infolist()}
    assert len(expected)==entries['files']==1236 and entries['longest']==prior['deepestPath']
    trials={}
    for name,suffix in [('compact','r'),('nested','家庭学习资料/机器学习 实验项目/资料检索/第四次核对/解压结果')]:
        trials[name]=attempt(shell,package,expected,suffix)
        print(name,trials[name],flush=True)
    assert trials['compact']['complete']
    assert trials['compact']['maximum'] < 260 <= trials['nested']['maximum']
    write(work/'long-zip.json',dict(commit=record['source'],manifest=record['manifest'],program=digest(SELF),
          archive=value,source=NAME,syntheticRejections=checks,entries=entries,trials=trials,released=True))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    run(Path(sys.argv[1]).resolve(strict=True))
