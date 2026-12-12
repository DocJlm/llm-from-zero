"""A separate offline supplement. Leave the previously evaluated GPT package intact."""
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from pathlib import Path
from part17_reader_zip import HERE,ROOT,digest,write
from hashlib import sha256

NAME='mod7-pairing'
DEST=ROOT/'docs/public/labs/gpt-protocols'/f'{NAME}.zip'
BASE=ROOT/'labs/29-gpt-early'
START="""两条演示换答案，模型会跟着改吗？
在这里打开终端，只需 Python 标准库。
python -B -X utf8 labs/29-gpt-early/pairing/check.py
python -B -X utf8 -m unittest discover -s labs/29-gpt-early/pairing
先读 labs/29-gpt-early/pairing/README.md。可选的训练和新评测需要 PyTorch 和 NumPy。
包内不含模型权重。来源与许可见 labs/29-gpt-early/SOURCES.md、LICENSE.md、THIRD_PARTY_NOTICES.md。
"""


def build():
    paths=[ROOT/'LICENSE.md',ROOT/'THIRD_PARTY_NOTICES.md',BASE/'SOURCES.md']
    paths.extend(BASE/'pairing'/n for n in ['PLAN.md','plan.json','pairs.py','predict.py','observed.json',
                                             'summary.json','check.py','test_pairs.py','README.md'])
    paths.extend(p for p in sorted((BASE/'mod7').rglob('*')) if p.suffix in ['.md','.json','.py'])
    assert len(paths)==37 and not any(p.is_symlink() for p in paths)
    parts={p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}
    parts['START.txt']=START.encode('utf8')
    with ZipFile(DEST,'w') as z:
        for name,raw in sorted(parts.items()):
            item=ZipInfo(NAME+'/'+name,(2026,12,12,0,0,0))
            item.create_system=3
            item.external_attr=0o100644<<16
            z.writestr(item,raw,compress_type=ZIP_DEFLATED)
    with ZipFile(DEST) as z:
        assert z.testzip() is None and len(z.namelist())==len(parts)
        assert all(z.read(NAME+'/'+k)==v for k,v in parts.items())
    output=dict(archive=DEST.relative_to(ROOT).as_posix(),bytes=DEST.stat().st_size,
                sha256=digest(DEST),checker=digest(Path(__file__)),
                members={k:sha256(raw).hexdigest() for k,raw in sorted(parts.items())})
    write(Path(__file__).with_suffix('.json'),output)
    print(len(parts),output['bytes'],output['sha256'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    build()
