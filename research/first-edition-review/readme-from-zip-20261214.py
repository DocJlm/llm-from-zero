"""Run the actual README example with no installed libraries and no source checkout on sys.path."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write


def check(python,folder,commands):
    entry = [python,'-B','-I','-S','-X','utf8']
    def run(*args):
        return subprocess.check_output(entry+list(args),cwd=folder,encoding='utf8',timeout=40)
    version,bits = run('-c','import sys,struct; print(sys.version.split()[0],struct.calcsize("P")*8)').split()
    records = []
    for command,k in zip(commands,[4,5],strict=True):
        args = ['labs/01-one-parameter/train.py','--steps',str(k),'--rate','0.1','--input','3']
        assert command.split()==['python',*args]
        plain = run(*args)
        answer = json.loads(run(*args,'--json'))
        steps = answer['history']
        assert len(steps)==k+1
        for n,row in enumerate(steps):
            gap = Fraction(2,2**n)
            assert row==dict(step=n,weight=2-gap,loss=Fraction(5,2)*gap**2,gradient=-5*gap)
        expected = 3*(2-gap)
        assert answer['inference']==dict(input=3,prediction=expected,weight=2-gap)
        assert plain.splitlines()[-1]==f'inference: {float(2-gap):.6f} * 3 = {float(expected):.6f}'
        records.append(dict(steps=k,weight=float(2-gap),prediction=float(expected),rounded=round(expected),
                            stdout=sha256(plain.encode()).hexdigest(),history=steps))
    assert records[0]['history']==records[1]['history'][:-1]
    assert records[0]['rounded']==records[1]['rounded']==6
    return dict(version=version,bits=int(bits),results=records)


def main(work,interpreters):
    stage, = work.glob('pages-*')
    proof = read(HERE/'physical-check-20261214.json')
    assert digest(stage/'manifest.json')==proof['stage']['manifest']
    section = (ROOT/'README.md').read_text('utf8').split('## 先试一个只需要 Python 的实验')[1].split('## 文件在哪里')[0]
    urls = re.findall(r'\]\((.*?)\)',section)
    assert all((ROOT/path).is_file() for path in urls)
    relative, = [p for p in urls if p.endswith('.zip')]
    key = relative.removeprefix('docs/public/')
    package = stage/'pages'/key
    chart = (stage/'pages/labs/archive-checksums.txt').read_text('utf8').splitlines()
    assert digest(package)==digest(ROOT/relative)
    assert [row for row in chart if row.endswith('  '+key)]==[digest(package)+'  '+key]
    assert package.stat().st_size==32145
    commands = [s for s in section.splitlines() if s.startswith('python ')]
    assert len(commands)==2 and all(v in section for v in ('1.875','1.9375','5.625','5.8125'))
    with TemporaryDirectory(dir=work,prefix='零基础 实验 ') as tmp, ZipFile(package) as z:
        folder = Path(tmp)/'first-four-labs'
        names = {}
        for info in z.infolist():
            first,sep,key = info.filename.partition('/')
            assert first=='first-four-labs' and sep and key not in names and not info.is_dir()
            dest = (folder/key).resolve()
            assert dest.is_relative_to(folder.resolve())
            raw = z.read(info)
            assert raw==(ROOT/key).read_bytes()
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(raw)
            names[key]=digest(dest)
        assert len(names)==21
        observed = [check(exe,folder,commands) for exe in interpreters]
        assert all(row['results']==observed[0]['results'] for row in observed)
    return dict(inputs=names,package=digest(package),bytes=package.stat().st_size,commands=commands,
                receipt=digest(HERE/'physical-check-20261214.json'),readme_section=sha256(section.encode()).hexdigest(),
                script=digest(Path(__file__)),observed=observed,isolated=True)


if __name__=='__main__':
    assert __debug__ and len(sys.argv)>=2
    info=main(Path(sys.argv[1]).resolve(strict=True),[sys.executable,*sys.argv[2:]])
    write(HERE/(Path(__file__).stem+'.json'),info)
    print([(s['version'],s['bits'],[v['prediction'] for v in s['results']]) for s in info['observed']])
