"""Frozen input checks for late first-edition paper reviews."""
from hashlib import sha256
from pathlib import Path
import subprocess
from part17_reader_zip import ROOT,HERE,digest,read,write


def blob(commit,path):
    return subprocess.check_output(['git','--no-replace-objects','show',commit+':'+path],cwd=ROOT)


def verified(path,identity):
    p=ROOT/path
    assert not p.is_symlink() and digest(p)==identity,path
    return p


def save(program,pin,slugs,report):
    pages={}
    for short in slugs:
        key='docs/zh-cn/papers/'+short+'.md'
        pages[key]=sha256(blob(pin,key)).hexdigest()
    record=dict(program=digest(program),helper=digest(Path(__file__)),author=pin,pages=pages,checks=report)
    out=program.with_suffix('.json')
    if out.exists():assert read(out)==record
    else:write(out,record)
