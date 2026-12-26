"""Verify the two denominators on actual released-to-stage inputs without generating answers."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, read, write, digest

SELF=Path(__file__).resolve()
REV='4fe16d2f79ed200c01f6bf47ea7e74fcd49b55e1'
OLD='f8541a4aefd6211a806b55b6ff68cf79f9980845'
LESSON='docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md'
ANCHOR='same-paper-two-rates'
PAGE='/llm-from-zero/'+LESSON[5:-3]+'#'+ANCHOR
PACKAGE='labs/evaluation-reliability/evaluation-reliability.zip'
SCORER='research/first-edition-review/part14-score-sheet.py'
SHEET='research/first-edition-review/part14-cpu-sheet/'
LAB='labs/82-task-evaluation/'


def exercise(pack,checksums):
    h,=[row.split('  ')[0] for row in checksums.read_text('utf8').splitlines() if row.endswith('  '+PACKAGE)]
    assert digest(pack)==h
    with ZipFile(pack) as z,TemporaryDirectory() as temp:
        folder=Path(temp)
        assert len(z.namelist())==len(set(z.namelist()))
        def get(key):
            body=z.read('evaluation-reliability/'+key)
            assert body==(ROOT/key).read_bytes()
            p=folder/key
            assert p.resolve().is_relative_to(folder)
            p.parent.mkdir(exist_ok=True,parents=True)
            with p.open('xb') as f:
                f.write(body)
            return body
        get(SCORER)
        plan=json.loads(get(SHEET+'plan.json'))
        assert set(plan['hashes'])=={'cases.jsonl','rubric.json'}
        for key,expected in plan['hashes'].items():
            assert sha256(get(LAB+key)).hexdigest()==expected
        grades=json.loads(get(SHEET+'grades.json'))['rows']
        assert plan['items']==[row['item_id'] for row in grades] and len(set(plan['items']))==12
        groups={'screen':[],'effective':[]}
        rows=[]
        for grade in grades:
            item=grade['item_id']
            attempt=json.loads(get(SHEET+item+'.json'))
            answer=json.loads(attempt['body'])
            choice,=answer['choices']
            message=choice['message']
            assert sha256(message['content'].encode()).hexdigest()==grade['answer_sha256']
            valid=attempt['http']==200 and 'error' not in answer and message['role']=='assistant' and bool(
                message['content'].strip()) and choice['finish_reason']=='stop'
            bits=grade['criteria']
            assert len(bits)==3 and all(type(v) is bool for v in bits+[grade['substantive_error']])
            quality=all(bits) and not grade['substantive_error']
            assert grade['quality_pass'] is quality
            if sum(bits)>=2:
                groups['screen'].append(item)
            if valid and quality:
                groups['effective'].append(item)
            if item=='E07':
                assert '2.4' in message['content'] and '已经正确应用了学习率' in message['content']
            rows.append(dict(id=item,criteria=bits,complete=valid,substantive_error=grade['substantive_error']))
        official=json.loads(subprocess.check_output([sys.executable,'-B','-S','-X','utf8',SCORER],cwd=folder))
        assert official['total']==dict(planned=12,complete=11,passed=3,effective=3)
        assert official['micro']=='1/4' and official['macro']=='2/9'
        assert groups=={'screen':['Q01','Q05','Q06','E07','E11'],'effective':['Q05','Q06','E11']}
        assert set(groups['effective'])<set(groups['screen'])
        examples=0
        for n in range(32):
            flags=[bool(n & (1<<j)) for j in range(5)]
            effective=flags[3] and not flags[4] and all(flags[:3])
            assert not effective or sum(flags[:3])>=2
            examples+=1
        chapter=(ROOT/LESSON).read_text(encoding='utf8')
        body=chapter.split('{#'+ANCHOR+'}')[1].split('## 练习')[0]
        for group in groups.values():
            assert '、'.join(group)+'。' in body
        assert all(token in body for token in ('42%','60%','3/12','25%','E07','2.4'))
        hashes={p.relative_to(folder).as_posix():digest(p) for p in sorted(folder.rglob('*')) if p.is_file()}
        assert len(hashes)==17
        return dict(zip_sha256=h,files=hashes,rows=rows,groups=groups,official=official,logic_combinations=examples)


def browser(out,cli):
    prior=import_module('evidence-slots-site-20261215')
    stage,build=prior.stage(out)
    assert build['source']==REV
    targets=read(out/'rehearsal-search.json')['extra']
    assert targets[0]['top'][0]==PAGE,targets[0]
    desired=exercise(stage/'pages'/PACKAGE,stage/'pages/labs/archive-checksums.txt')
    payload=dict(base=f'http://127.0.0.1:{prior.http.PORT}/llm-from-zero/',target=PAGE,query=targets[0]['query'],
                 groups=desired['groups'],out=out.as_posix(),package=PACKAGE)
    driver=out/'same-paper.js'
    driver.write_text(SELF.with_suffix('.js').read_text('utf8').replace('__CONFIG__',json.dumps(payload)),'utf8')
    with prior.http.serve(out,stage/'pages'):
        result=prior.http.cli_run.exercise(str(cli),driver)
    assert not result['errors'],str(result['errors'])[:240]
    result.update(revision=REV,manifest=build['manifest'],query=targets[0]['query'],
                  program=digest(SELF.with_suffix('.js')),runner=digest(Path(prior.http.cli_run.__file__)))
    for row in result['visits']:
        assert row['download']==desired['zip_sha256']
        for layout in row['layouts']:
            layout['sha256']=digest(out/layout['shot'])
    assert [(r['width'],l['size']) for r in result['visits'] for l in r['layouts']]==[
        (320,17),(320,22),(1440,17),(1440,22)]
    write(out/'same-paper-ui.json',result)
    print('Verified',[(r['width'],r['dark']) for r in result['visits']])


def verify(old,out):
    prior=import_module('evidence-slots-site-20261215')
    stage,build=prior.stage(out)
    assert build['source']==REV
    original,baseline=prior.stage(old)
    assert baseline['source']==OLD and build['driver']==digest(HERE/'physical-stage-20261214.py')
    previous,current=original/'pages',stage/'pages'
    def pages(root):
        return {p.relative_to(root).as_posix() for p in (root/'zh-cn').rglob('*.html')}
    names=pages(previous)
    assert len(names)==556 and names==pages(current)
    changed=[name for name in sorted(names) if prior.main_body(previous/name)!=prior.main_body(current/name)]
    assert changed==[LESSON[5:-3]+'.html'],changed[:6]
    def large_chunks(root):
        return {p.name:p.stat().st_size for p in sorted((root/'assets/chunks').glob('*.js'))
                if p.stat().st_size>500000}
    chunks=dict(previous=large_chunks(previous),current=large_chunks(current))
    assert ANCHOR.encode() in prior.main_body(current/changed[0])
    assert ANCHOR.encode() not in prior.main_body(previous/changed[0])
    logs=(out/'node.log').read_text('utf8').splitlines()
    assert all(key in logs for key in ('# pass 720','# fail 0','# skipped 0','# cancelled 0'))
    pkg=read(out/'package/receipt.json')
    sent=read(out/'transport.json')
    assert pkg==sent['prepared'] and pkg['rehearsal'] and pkg['commit']==REV
    assert not any(r['uploaded'] for r in [pkg,build,sent,read(stage/'manifest.json')])
    assert pkg['manifest_sha256']==build['manifest'] and pkg['git_objects']==build['git_objects']
    assert digest(out/'package'/pkg['package'])==pkg['gzip_sha256']
    assert sent['read_back']==pkg['tree_deployed'] and sent['local_http_responses']==30 and sent['tests']==19
    searches=read(out/'rehearsal-search.json')
    assert searches['script']==digest(HERE/'compare-rehearsal-search.mjs')
    assert searches['before']['commit']==OLD and searches['current']['manifest']==build['manifest']
    assert searches['before']['manifest']==baseline['manifest']
    assert searches['empty']==read(old/'rehearsal-search.json')['empty']
    assert searches['queries']==758 and searches['targets']==92 and not searches['unrouted']
    assert len(searches['carried'])==27 and not searches['changedTargets']
    assert len(searches['extra'])==3 and all(r['top']==[PAGE] and r['hits']==1 for r in searches['extra'])
    assert {d['query'] for d in searches['deltas']}=={'p','的'}
    assert all(not d['drop'] and not d['first16Changed'] and d['add']==[PAGE] for d in searches['deltas'])
    catalog=read(out/'catalog-title-check.json')
    assert catalog['script']==digest(HERE/'catalog-title-check-20261215.mjs')
    assert catalog['entry']==searches['current']['index'] and catalog['commit']==REV
    assert sum(v['first'] for v in catalog['totals'].values())==556
    reader=read(out/'same-paper-ui.json')
    assert reader['revision']==REV and reader['program']==digest(SELF.with_suffix('.js'))
    assert reader['manifest']==build['manifest'] and reader['runner']==digest(Path(prior.http.cli_run.__file__))
    assert reader['query']==searches['extra'][0]['query']
    sample=exercise(stage/'pages'/PACKAGE,stage/'pages/labs/archive-checksums.txt')
    assert not reader['errors']
    for row in reader['visits']:
        assert row['download']==sample['zip_sha256']
        for layout in row['layouts']:
            assert layout['sha256']==digest(out/layout['shot'])
    source=subprocess.check_output(['git','--no-optional-locks','show',REV+':'+LESSON],cwd=ROOT)
    assert source==(ROOT/LESSON).read_bytes()
    result=dict(revision=REV,script=digest(SELF),browser=digest(SELF.with_suffix('.js')),lesson=digest(ROOT/LESSON),
                exercise=sample,ui=reader,manifest=build['manifest'],seconds=build['seconds'],
                node_tests=720,publication_tests=sent['tests'],transfer=sent['transferred'],
                read_back=sent['read_back'],local_responses=sent['local_http_responses'],
                comparison=OLD,pages_compared=len(names),main_changed=changed,chunks_over_500000_bytes=chunks,
                titles=catalog['totals'],saved_queries=searches['queries'],saved_targets=searches['targets'],
                deltas=searches['deltas'],changed_targets=searches['changedTargets'],extra=searches['extra'],
                carried=len(searches['carried']),empty=searches['empty'],published=False,
                reports={key:digest(out/key) for key in ['build.json','node.log','rehearsal-search.json',
                         'catalog-title-check.json','same-paper-ui.json','package/receipt.json','transport.json']})
    write(SELF.with_suffix('.json'),result)
    print(sent['read_back']['files'],sent['transferred'],'bytes',len(searches['deltas']),'search differences')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    if sys.argv[1]=='sheet':
        result=exercise(ROOT/'docs/public'/PACKAGE,ROOT/'docs/public/labs/archive-checksums.txt')
        print(result['groups'],result['official']['total'])
    elif sys.argv[1]=='browser':
        browser(Path(sys.argv[2]).resolve(strict=True),Path(sys.argv[3]).resolve(strict=True))
    elif sys.argv[1]=='verify':
        verify(Path(sys.argv[2]).resolve(strict=True),Path(sys.argv[3]).resolve(strict=True))
    else:
        raise ValueError('Expected sheet, browser or verify')
