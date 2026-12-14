"""Compare the two staged sites and exercise the new questions through real reader links."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import re
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

preview = import_module('physical-http-20261214')
lesson = import_module('check-calls-20261214')
body = import_module('reader-site-review-20261214').main_body
PIN = 'd0f15df1bd25dc43800c2359fb29f3f47a49ae78'


def compare(old, out, cli):
    prior = read(HERE/'reader-site-review-20261214.json')
    original, = old.glob('pages-*')
    stage, = out.glob('pages-*')
    build = read(out/'build.json')
    assert not build['uploaded'] and build['code']==0 and build['source']==PIN
    assert build['manifest']==digest(stage/'manifest.json')
    assert prior['build']['manifest']==digest(original/'manifest.json')
    assert build['log']==digest(out/'build.log') and build['samples']==digest(out/'samples.jsonl')
    raw = read(HERE/'check-calls-20261214.json')
    paths = [p.relative_to(ROOT/'docs').with_suffix('.html').as_posix() for p in (lesson.PAGE,lesson.SCORING)]
    assert raw['pages']=={p.name:digest(p) for p in (lesson.PAGE,lesson.SCORING)}
    groups = [{k.relative_to(d/'pages').as_posix() for k in (d/'pages/zh-cn').rglob('*.html')}
              for d in (original,stage)]
    assert groups[0]==groups[1] and len(groups[0])==556
    changed = [k for k in sorted(groups[0]) if body(original/'pages'/k)!=body(stage/'pages'/k)]
    print('Changed main elements',changed,flush=True)
    assert changed==paths
    part=lesson.PAGE.read_text(encoding='utf8').split('{#missing-test-call}',1)[1].split('\n## ',1)[0]
    source,=re.findall(r'~~~python\n(.*?)\n~~~',part,re.S)
    assert sha256((source+'\n').encode()).hexdigest()==raw['observed'][0]['lesson']['variants'][0]['sha256']
    config=dict(base=f'http://127.0.0.1:{preview.PORT}/llm-from-zero/',work=out.as_posix(),source=source)
    script=Path(__file__).with_suffix('.js')
    run=out/'call-reader.js'
    run.write_text(script.read_text(encoding='utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    with preview.serve(out,stage/'pages'):
        result=preview.cli_run.exercise(str(cli),run)
    assert not result['errors'],result['errors']
    assert [(v['width'],v['dark']) for v in result['visits']]==[(320,True),(1280,False)]
    shots={}
    for v in result['visits']:
        for key,order in [('part2',206),('part14',1403)]:
            name=f"answer-{order}-{v['width']}.png"
            for prefix in (['top-', 'end-'] if 'last' in v[key] else ['']):
                shots[prefix+name]=digest(out/(prefix+name))
    entry=dict(script=digest(Path(__file__)),program=digest(script),build=build,previous=prior['build']['source'],
               lesson=digest(HERE/'check-calls-20261214.json'),main_changed=changed,main_same=len(groups[0])-len(changed),
               visits=result,shots=shots)
    write(Path(__file__).with_suffix('.json'),entry)
    for v in result['visits']:
        print(v['width'],[v[k]['y'] for k in ('start','forward','back')])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Use ordinary mode')
    compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
