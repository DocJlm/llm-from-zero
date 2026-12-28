"""Build the third GLM-V handout from the path-corrected reader ZIP."""
import io,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from paper_inputs_20261228 import ROOT,read,write,digest,blob
from lab_archive_20261228 import sha,call

HERE=Path(__file__).resolve()
BASE='9a0e4f5af623a92479fefea140f25a0c6911f855'
SLUG='glmv-curriculum-sampling'
LAB='labs/130-'+SLUG
PUBLIC='docs/public/'+LAB+'/'
SOURCE=PUBLIC+SLUG+'-v2.zip'
DEST=PUBLIC+SLUG+'-v3.zip'
PAGE='docs/zh-cn/labs/'+SLUG+'.md'
PAPER='docs/zh-cn/papers/glmv.md'
GUIDE=LAB+'/README.md'
OLD='[GLM-V报告v6，第3.2节](https://arxiv.org/abs/2507.01006v6)'
NEW='[GLM-V 报告 v6，第 5.3 节及第 5.3.1 节](https://arxiv.org/pdf/2507.01006v6#page=12)'


def manifest(items):
    return dict(scope='all members except this manifest',
                files=[dict(path=k,bytes=len(v),sha256=sha(v)) for k,v in sorted(items.items())])


def build():
    raw=blob(BASE,SOURCE)
    assert sha(raw)=='8d56fab547fe4c1473b4ab69d1df29c1bcae57cacc112a6d2e3bde80ae26b0ec'
    with ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None and len(z.namelist())==17
        old={k:z.read(k) for k in z.namelist()}
    data=old.copy()
    saved=json.loads(data.pop('MANIFEST.json'))
    assert saved['files']==manifest(data)['files']
    data[PAGE]=(ROOT/PAGE).read_bytes()
    data[PAPER]=(ROOT/PAPER).read_bytes()
    assert NEW.encode() in data[PAGE] and ('/'+DEST.removeprefix('docs/public/')).encode() in data[PAGE]
    assert OLD.encode() in data[GUIDE]
    data[GUIDE]=data[GUIDE].replace(OLD.encode(),NEW.encode())
    assert NEW.encode() in (ROOT/GUIDE).read_bytes()
    assert all(OLD.encode() not in d for d in data.values())
    data['START.txt']=("""第三版讲义
先按下方命令运行原有的第二版程序。再读带读里的两张题单，比较“有对有错”和“刚好两对两错”。程序统计前一种情况。
本次更正课程采样和奖励章节号，更新实验页、带读、实验说明与包内校验表。沿用第二版的程序、输入、参考结果、来源和许可。
扩采样见 GLM-V 报告 v6 第 13 页第 5.3.1 节。下列原包摘要是旧版记录，第三版下载请用网站提供的 SHA-256 校验。

""".encode()+data['START.txt'])
    data['MANIFEST.json']=(json.dumps(manifest(data),ensure_ascii=False,indent=2)+'\n').encode()
    changed=sorted(k for k in old if old[k]!=data[k])
    assert set(changed)=={'MANIFEST.json','START.txt',PAGE,PAPER,GUIDE}
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for name,content in sorted(data.items()):
            header=ZipInfo(name,(2026,12,28,0,0,0))
            header.create_system=3
            header.external_attr=0o100644<<16
            z.writestr(header,content,compress_type=ZIP_DEFLATED)
    package=buf.getvalue()
    with TemporaryDirectory(prefix='glmv-') as tmp,ZipFile(io.BytesIO(package)) as z:
        folder=Path(tmp).resolve()
        assert z.testzip() is None and {k:z.read(k) for k in z.namelist()}==data
        for name,content in data.items():
            f=(folder/name).resolve()
            assert f.is_relative_to(folder)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(content)
        cmd=[LAB+'/run.py','--out','labs/runs/my-run.json']
        call(folder,*cmd,stdlib=True)
        out=folder/'labs/runs/my-run.json'
        assert read(out)==read(folder/LAB/'results/reference-v1.json')
        assert digest(out)==digest(folder/LAB/'results/reference-v1.json')
        call(folder,*cmd,stdlib=True,expected=2)
        assert digest(out)==digest(folder/LAB/'results/reference-v1.json')
        assert 'Checks require assertions' in call(folder,'-O',cmd[0],'--out','other.json',stdlib=True,expected=1)
        assert not (folder/'other.json').exists()
        result=digest(out)
    assert not Path(tmp).exists()
    record=dict(base=BASE,program=digest(HERE),previous=sha(raw),current=sha(package),
                changed=changed,before=sha(blob(BASE,PAGE)),page=digest(ROOT/PAGE),paper=digest(ROOT/PAPER),
                members=len(data),bytes=len(package),result=result,negativeChecks=2,released=True)
    return record,package


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if sys.argv[1:] not in ([],['--write']):raise ValueError('unexpected argument')
    record,archive=build()
    sums=PUBLIC+'SHA256SUMS.txt'
    original=blob(BASE,sums).decode().splitlines()
    entries={line.split()[1]:line.split()[0] for line in original}
    for name,h in entries.items():assert sha(blob(BASE,PUBLIC+name))==h
    entries[Path(DEST).name]=sha(archive)
    lines=''.join(entries[k]+'  '+k+'\n' for k in sorted(entries)).encode()
    record['sums']=sha(lines)
    receipt=HERE.with_suffix('.json')
    if sys.argv[1:]:
        assert not receipt.exists() and (ROOT/sums).read_bytes()==blob(BASE,sums)
        with (ROOT/DEST).open('xb') as f:f.write(archive)
        (ROOT/sums).write_bytes(lines)
        write(receipt,record)
    assert read(receipt)==record
    for name,raw in ((DEST,archive),(sums,lines)):
        f=ROOT/name
        assert (f.read_bytes() if f.exists() else blob('HEAD',name))==raw
    print(record)
