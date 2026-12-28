"""Compare the staged Granite table and every length choice to the downloaded CPU exercise."""
from importlib import import_module
from pathlib import Path
from hashlib import sha256
import json
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
SCRIPT=SELF.with_suffix('.js')
LAB=import_module('history-branches-20261228')
STAGE=import_module('visual-scoring-site-20261228-final')
HTTP=STAGE.base.http


def compare(work,cli):
    build,site=STAGE.locate(work)
    receipt=read(LAB.SELF.with_suffix('.json'))
    assert receipt['driver']==digest(LAB.SELF) and receipt['commit']==STAGE.PIN
    for p,v in receipt['pages'].items():assert digest(ROOT/p)==v
    assert all(LAB.verify(f).is_file() for f in LAB.M['release_figures'])
    refs={k['path']:k['name'] for k in read(site/'manifest.json')['release']}
    path=LAB.PATH.removeprefix('docs/public/')
    archive=site/'release'/refs[path] if path in refs else site/'pages'/path
    assert digest(archive)==receipt['cpu']['zip']
    mod=dict(__file__=str(LAB.SRC/'run.py'),__name__='exercise')
    exec(compile((LAB.SRC/'run.py').read_bytes(),'run.py','exec'),
         mod)
    configs=read(LAB.SRC/'profiles.json')
    base=f'http://127.0.0.1:{HTTP.PORT}/llm-from-zero/'
    source=work/'table-check.js'
    source.write_text(SCRIPT.read_text('utf8').replace('__CONFIG__',json.dumps(dict(base=base,folder=work.as_posix()))),'utf8')
    with HTTP.serve(work,site/'pages'):
        test=HTTP.cli_run.exercise(str(cli),source)
    assert not test['errors'] and len(test['visits'])==132 and len(test['images'])==2
    hit=set()
    for entry in test['visits']:
        n=entry['tokens']
        b=entry['batch']
        w=entry['bytes']
        hit.add((entry['width'],b,w,n))
        expected=[mod['ledger'](p,n,b,w) for p in configs.values()]
        amounts=[v[key] for v in expected for key in ('kv_bytes','conv_bytes','ssm_bytes','total_bytes')]
        assert amounts==entry['amounts']
        d=amounts[7]-amounts[3]
        assert entry['delta']==('两种Micro的历史载荷相等。' if d==0 else
            'H-Micro比Micro'+('多' if d>0 else '少')+f'用{abs(d):,}字节。')
        if b==2 and w==2 and n in (528,529,530):
            for i,k in enumerate(['micro','h-micro']):
                assert receipt['cpu']['observed'][k]['lengths'][n-528]==[n,expected[i]]
    assert hit=={(width,b,w,n) for width in [320,1280] for b in [1,2,8] for w in [2,4]
                 for n in [0,1,7,8,512,528,529,530,4096,65536,131072]}
    proof=dict(source=STAGE.PIN,build=build['manifest'],browser=digest(SCRIPT),driver=digest(SELF),
               tests=len(hit),values=len(hit)*16,readback=receipt['cpu']['zip'],cpu=digest(LAB.SELF.with_suffix('.json')),
               rows=sha256(json.dumps(test['visits'],ensure_ascii=False).encode()).hexdigest(),
               inputs=[sorted(set(v[i] for v in hit)) for i in range(4)],
               pictures={p:digest(work/p) for p in test['images']},errors=test['errors'],uploaded=False)
    if not SELF.with_suffix('.json').exists():write(SELF.with_suffix('.json'),proof)
    assert proof==read(SELF.with_suffix('.json'))
    print(proof['tests'],proof['values'],proof['rows'])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
