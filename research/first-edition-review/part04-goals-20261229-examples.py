"""Run Part IV code listings as independent programs and match both old and new examples."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=import_module('part04-listings-20261229')
DRIVER=import_module('part04-cpu')


def cases(number, code, text):
    if 'for w in (torch.ones' in code:
        assert 'cannot be multiplied' in text and 'same dtype' in text and '[[3.0, 3.0, 3.0]]' in text,text
        return 'differentShapeAndType'
    if 'params.grad.tolist' in code:
        assert text=='[5.0, 7.0] [2.0, 0.0]',text
        return 'shared'
    if 'for scores in (z.transpose' in code:
        assert text.splitlines()==['(1, 2, 2) 0.287682','(1, 2, 2) 0.693147'],text
        return 'axes'
    if 'for rate in (0.01, 0.05)' in code:
        values=[float(s.split()[-1]) for s in text.splitlines()]
        assert values==[31.225725,3.458181,0.200091,54.11685,51.622865,28.517102,
                        3.093125,0.208529,0.169744,51.62125,40.072367,0.261919],text
        return 'fixedBudget'
    if 'stream = iter(loader)' in code:
        assert text.splitlines()==['False False [10, 20]','True True [10, 20]'],text
        return 'generator'
    assert number==413 and 'probe = torch.zeros' in code and text.endswith('本次实际设备： cpu'),text
    return 'allocation'


def run():
    assert sys.version_info[:2]==(3,12) and DRIVER.torch.__version__=='2.8.0+cpu' and DRIVER.numpy.__version__=='2.5.3'
    inputs=[Path(__file__),Path(BASE.__file__),Path(DRIVER.__file__),HERE/'part04-cpu.json',
            ROOT/'labs/16-validation-checkpoints/validation_checkpoints.py',*sorted(BASE.PAGES.glob('*.md'))]
    def snapshot():
        return {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in inputs}
    before=snapshot()
    _,older=BASE.inventory()
    pages=DRIVER.check_pages()
    assert before==snapshot()
    rows=[]
    for page in pages:
        n=page['number']
        path=BASE.PAGES/(page['chapter']+'.md')
        assert page['sha256']==before[path.relative_to(ROOT).as_posix()]
        code=BASE.blocks(path.read_bytes())
        assert list(code)==[r['fence'] for r in page['runs']]
        previous,baseline=older[n]
        lookup={s:i for i,s in previous.items()}
        for r in page['runs']:
            i,text=r['fence'],r['stdout']
            assert not r['stderr'],(n,i,r['stderr'][:240])
            if code[i] in lookup:
                label=BASE.check_result(n,lookup[code[i]],text,baseline)
            else:
                label=cases(n,code[i],text)
            rows.append([n,i,label,sha256(text.encode()).hexdigest() if label=='sameOutput' else text])
    assert len(pages)==13 and len(rows)==61
    assert sum(r[2]=='sameOutput' for r in rows)==52
    assert sum(r[2]=='newOutput' for r in rows)==2
    assert sum(r[2]=='timing' for r in rows)==1
    return dict(python=sys.version.split()[0],torch=DRIVER.torch.__version__,numpy=DRIVER.numpy.__version__,
                inputs=before,rows=rows)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    data=run()
    print(len(data['rows']),[(n,i,s) for n,i,s,_ in data['rows'] if s!='sameOutput'])
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
