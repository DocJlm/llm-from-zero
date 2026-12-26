"""Join 19 fresh receipts to five prior runs. Read reports without a training runtime."""
from pathlib import Path
import json
import sys

from relocation_inputs import HERE,PUBLIC,DIGEST,checksum,save

STEM='reader-runs-20261227'
TABLE=HERE.parents[1]/'docs/.vitepress/recorded-paths.json'
ROWS=json.loads(TABLE.read_bytes())
FILES={'':[2,3,4,5,6,8,9,11,12,13,14,15,16,19,21,22,23],'-examples':[10,20]}


def read(file):
    return json.loads(file.read_bytes())


def combine(tag,ids,stage):
    file=HERE/(STEM+tag+'.json')
    if stage is None:
        group=read(file)
    else:
        rows=[read(stage/f'{i}.json') for i in ids]
        env=rows[0]['environment']
        for row in rows:assert row.pop('environment')==env
        group={'environment':env,'entries':rows}
    assert group['environment']['code']==checksum(HERE/'reader_copies.py')
    assert [r['row'] for r in group['entries']]==ids
    for item in group['entries']:
        i=item['row']
        stem=STEM+{10:'-cifar',20:'-star'}.get(i,'')
        assert item['driver']==checksum(HERE/(stem+'.py'))
        result=item['record']
        assert result['example']==ROWS[i]['member'] and result['zip']==ROWS[i]['path']
        assert all(c['exit']==(1 if i==20 and '--resolution 32' in c['command'] else 0)
                   for c in result['commands'])
        if not tag:
            assert len(result['evidence']['lines'])==len(result['commands'])>0
        for pair in result['evidence'].get('pairs',[]):
            assert pair['new_sha256']==pair['saved_sha256'] and pair['same_json']
    if stage is not None:save(file,group)
    return group


def check(stage):
    old={}
    for name in ['lab117','lab120','lab149','readers-122','readers-123']:
        row=read(HERE/('relocation-20261226-'+name+'.json'))
        if 'first' in row:
            assert row['first']['sha256']==row['second']['sha256']
            row=row['first']
        key=row.get('path',row.get('download'))
        old[key.removeprefix('pages/')]=row.get('hash',row.get('sha256'))
    both=[combine(tag,ids,stage) for tag,ids in FILES.items()]
    assert both[0]['environment']==both[1]['environment']
    reports=[r['record'] for f in both for r in f['entries']]
    files={r['zip']:r['sha256'] for r in reports}
    assert len(files)==19 and len(old)==5 and not set(files)&set(old)
    expected={r['path']:r['hash'] for r in ROWS}
    assert files|old==expected and len(expected)==24
    for k,h in expected.items():
        assert checksum(PUBLIC/k)==DIGEST[k]==h
    assert sum(len(r['commands']) for r in reports)==59
    assert sum(len(r['evidence'].get('pairs',[])) for r in reports)==10
    assert sum(len(r['commands']) for r in reports[:-2])==52
    assert sum(c['exit']!=0 for r in reports for c in r['commands'])==1
    print('verified',len(expected),'packages;',len(reports),'new.',{f:sum(r[f] for r in reports)
                                                                  for f in ['members','scripts','added']})
    if stage is not None:
        assert {p.name for p in stage.iterdir()}=={f'{i}.json' for ids in FILES.values() for i in ids}
        for f in both:
            for row in f['entries']:
                assert read(stage/(str(row['row'])+'.json'))=={'environment':f['environment'],**row}


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    check(Path(sys.argv[1]).resolve(strict=True) if len(sys.argv)>1 else None)
