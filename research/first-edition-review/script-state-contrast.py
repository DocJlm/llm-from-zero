"""Check rendered foreground and background pairs of the three-keyword example."""
from importlib import import_module
import json
from pathlib import Path
import sys
from urllib.request import urlopen
from part17_reader_zip import HERE, digest, write

def measure(cli,work,folder,port,mode,commit):
    src=Path(__file__).with_suffix('.js')
    site=f'http://127.0.0.1:{port}/llm-from-zero/zh-cn/'
    with urlopen(site+'labs/script-state',timeout=30) as r:
        assert r.read()==(folder/'zh-cn/labs/script-state.html').read_bytes()
    script=work/f'contrast-{mode}.js'
    cfg=dict(folder=work.as_posix(),root=site,mode=mode)
    script.write_text(src.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),encoding='utf8')
    row=import_module('kimi-sparse').exercise(cli,script)
    assert len(row['results'])==6 and not row['errors']
    assert all(len(r['texts'])==15 and not r['overflow'] for r in row['results'])
    low=[]
    for theme in (True,False):
        readings=[r for r in row['results'] if r['dark']==theme]
        assert [r['width'] for r in readings]==[320,390,1280]
        assert all(r['texts']==readings[0]['texts'] for r in readings)
        low.append(sorted((v['ratio'],k) for k,v in readings[0]['texts'].items()))
    css={p.name:digest(p) for p in (folder/'assets').glob('*.css') if b'.script-state[' in p.read_bytes()}
    assert len(css)==1
    screens={t:digest(work/f'{mode}-{t}-contrast.png') for t in ('light','dark')}
    report=dict(mode=mode,commit=commit,checker=digest(src),driver=digest(Path(__file__)),styles=css,shots=screens,
                widths=[320,390,1280],dark=row['results'][3]['texts'],light=row['results'][0]['texts'])
    write(HERE/f'script-state-contrast-{mode}.json',report)
    print(mode,[p[:3] for p in low],flush=True)
    assert (min(p[0][0] for p in low)<4.5) == (mode=='before')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    measure(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4]),sys.argv[5],sys.argv[6])
