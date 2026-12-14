"""Enumerate every selection under each rule and compare the SVG, text and visible controls."""
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write


def cases():
    columns=[['预约','收取柜码','开柜取机'],['出示证件','签字','当面领机']]
    for strict in (False,True):
        for n in range(8):
            bits=f'{n:03b}'
            keep=[i for i in (1,2) if bits[i-1]==bits[i]]
            changes='、'.join(str(i+1) for i in (1,2) if i not in keep)
            chosen=[25+50*int(x) for x in bits]
            yield dict(strict=strict,steps=bits,labels=[columns[int(bit)][i] for i,bit in enumerate(bits)],
                       rule='还要同一流程' if strict else '只看步号',edges=4 if strict else 8,
                       active=[chosen[i-1:i+1] for i in (1,2) if not strict or i in keep],
                       diagnosis='第 '+changes+' 步换了流程' if changes else '三步都能在'+['自助柜','服务台'][n//7]+'的说明里找到',
                       outcome='规则允许 '+('2' if strict else '8')+' 条路线，所选路线'+('被拦下' if strict and changes else '能通过'))


def run(work,kind,port,cli):
    assert kind in ['normal','pages'] and __debug__
    full=(work/(kind+'-preview.json')).exists()
    build=read(work/(kind+('-preview' if full else '')+'.json'))
    assert build['kind']==kind and not build['deployable'] and not build['uploaded']
    if full:
        engine=import_module('joined-book')
        engine.HEAD=build['commit']
        assert build['driver']==digest(HERE/'local-book-preview.mjs')
    else:
        assert build['driver']==digest(HERE/'routes-preview.mjs') and not build['completeSite']
        for path,expected in build['hashes'].items():
            assert digest(work/kind/path)==expected
    targets=read(HERE/'routes-search-cases.json')['targets'][-3:]
    data=dict(work=work.as_posix(),kind=kind,targets=targets,cases=list(cases()),
              base=f'http://127.0.0.1:{int(port)}/llm-from-zero/')
    program=HERE/'routes-ui.js'
    js=work/(kind+'-browser.js')
    js.write_text(program.read_text('utf8').replace('__CONFIG__',json.dumps(data)),encoding='utf8')
    if full:
        with engine.local(work,kind,port):
            report=import_module('kimi-sparse').exercise(cli,js)
    else:
        report=import_module('fraction-ui').partial(work,kind,port,cli,js)
    assert not report['errors'],report['errors'][:5]
    assert [r['width'] for r in report['results']]==[320,1280]
    for entry in report['results']:
        assert entry['dark']==(entry['width']==320) and entry['queries']==[t['query'] for t in targets]
        expected=[[s['strict'],s['steps'],s['edges'],len(s['active'])] for s in data['cases']]
        assert entry['checked']==[dict(px=size,rows=expected) for size in (17,22)]
        entry['shots']={name:digest(work/name) for name in entry['shots']}
        assert len(entry['shots'])==6
        print(kind,entry['width'],entry['math'],entry['returnTo'],len(entry['shots']))
    label='full' if full else 'partial'
    source=build['commit'] if full else build['revision']
    write(HERE/f'routes-ui-{label}-{kind}.json',dict(
        revision=source,stamp=digest(work/(kind+('-preview' if full else '')+'.json')),
        report=report,script=digest(program),runner=digest(Path(__file__)),kind=kind,
        cases=len(data['cases']),full=full,uploaded=False))


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),*sys.argv[2:])
