"""Exercise changed teaching examples in an isolated working directory, with no downloads."""
import json
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import os
import re
import subprocess
import sys

base = import_module('part02-goals-20261229')
flow = base.flow
ROOT = base.ROOT
SLUGS = base.SLUGS


def listing(number,*markers):
    text=(flow.DOCS/(SLUGS[number]+'.md')).read_text('utf8')
    blocks=[s for _,s in re.findall(r'^(`{3}|~{3})[^\n]*\n(.*?)^\1',text,re.M|re.S)]
    return flow.listing(blocks,*markers)


def retried(study):
    source=listing(203,'while attempts < 3:')
    script=flow.save(study,'retry_score.py',source)
    results=[]
    for lines,rounds,value in [
        (['8'],1,8), (['0'],1,0), (['八','11','0'],3,0), (['八','11','11'],3,None),
        (['','10'],2,10), (['8.5','-1','十'],3,None), (['-1','11','10'],3,10),
    ]:
        out=flow.run([sys.executable,script],study,stdin='\n'.join(lines)+'\n').stdout
        assert out.count('答对几道？')==rounds
        assert re.findall(r'第 (\d) 次',out)==[str(i+1) for i in range(rounds)]
        assert out.count('请填整数。')==sum(s in ['','八','8.5','十'] for s in lines)
        assert out.count('题数应在 0 到 10 之间。')==sum(s in ['-1','11'] for s in lines)
        success='已接受' in out
        assert success==(value is not None) and ('没有成绩' in out) != success
        assert out.rstrip().endswith('三次都没填对，没有成绩。' if value is None else f'已接受 {value} 道。')
        results.append([lines,rounds,value])
    return results


def files(study):
    def run(source,status=0,mode=()):
        script=flow.save(study,'exercise.py',source)
        return flow.run([sys.executable,*mode,script],study.parent,status=status)
    tool=listing(204,'def validate_records(','def summarize(')
    flow.save(study,'practice_tools.py',tool)
    columns=listing(204,'for row in [first, second]:')
    assert run(columns).stdout.splitlines()==['0.8','0.8']
    diff=listing(204,'first_two = ids[0:2]').replace('["r003", "r001", "r003"]','["r003", "r003", "r001"]')
    ids=run(diff).stdout.splitlines()
    assert ids==["['r003', 'r003']", "['r003', 'r001']", '3 2']
    flow.save(study,'practice_io.py',listing(205,'def load_records_json(path):'))
    data=study/'data'
    data.mkdir()
    original=listing(205,'[\n  {"id": "r001"', '"id": "r004"')
    flow.save(data,'practice.json',original)
    process=listing(205,'report_text = json.dumps(report,')
    assert 'JSONL 副本一致： True' in run(process).stdout
    report=data/'report.json'
    old=report.read_bytes()
    assert json.loads(old)['accuracy']==.6
    copy=data/'practice-copy.jsonl'
    good=copy.read_bytes()
    changed=good.replace(b'"correct": 10',b'"correct": "10"')
    assert good!=changed
    copy.write_bytes(changed)
    assert 'JSONL 副本一致： True' in run(process).stdout and copy.read_bytes()==good
    check=listing(205,'"check-lines.jsonl"')
    lines=good.splitlines(keepends=True)
    bad_cases=[]
    for pattern,message in [
        (changed,'第 2 行：correct 必须是整数'),
        (lines[0]+b'   \n'+b''.join(lines[2:]),'第 2 行是空白行'),
        (lines[0]*2,'第 2 行的编号 r001 已在第 1 行出现'),
        (lines[0]+b'{\n','第 2 行：'),
        (good,'读到 4 条记录。')]:
        path=data/'check-lines.jsonl'
        path.write_bytes(pattern)
        out=run(check).stdout.strip()
        assert message in out and path.read_bytes()==pattern
        bad_cases.append(out)
    assert run(listing(205,'path.read_text(encoding="utf-8").splitlines()')).stdout.splitlines()==[
        '第一行备注','第二行备注','1']
    logger=listing(206,'import logging','logger.info(')
    script=flow.save(study,'report_log.py',logger)
    events=[]
    for name in ('小齐','小林'):
        for level in ('INFO','WARNING'):
            body=logger.replace('wanted = "小齐"',f'wanted = "{name}"').replace('level=logging.INFO','level=logging.'+level)
            script.write_bytes(body.encode())
            output=flow.run([sys.executable,'-X','utf8',script],study)
            log=output.stderr.splitlines()
            assert len(log)==(2 if level=='INFO' else int(name=='小齐'))
            assert not any(s in output.stderr for s in ['小齐','小林','小周','r001','r002'])
            assert json.loads(output.stdout)['accuracy']==(None if name=='小齐' else .8)
            events.append([level,name,log])
    script.write_bytes(logger.encode())
    env=dict(os.environ,PATH=str(Path(sys.executable).parent)+os.pathsep+os.environ['PATH'])
    subprocess.run([os.environ['COMSPEC'],'/d','/c','python -X utf8 report_log.py > report.json 2> events.txt'],
                   cwd=study,env=env,check=True,timeout=45)
    assert (study/'events.txt').read_text('utf8').splitlines()==events[0][-1]
    assert json.loads((study/'report.json').read_bytes())['accuracy'] is None and report.read_bytes()==old
    check_calls=listing(206,'def check_extra():')
    invoked=check_calls.replace('\ncheck_full()\n','\ncheck_full()\ncheck_extra()\n')
    assert run(check_calls).stdout.splitlines()==['检查整页','检查结束']
    assert '第五题没地方放' in run(invoked,1).stderr
    assert run(invoked.replace('count // 4','(count + 3) // 4')).stdout.splitlines()==['检查整页','检查多出的一题','检查结束']
    book=listing(207,'class PracticeBook:')+'\n'+listing(207,'def find(self, record_id)')
    find=listing(207,'book.find("r001")')
    flow.save(study,'practice_book.py',book)
    for mode in [(),('-O',)]:
        assert run(find,mode=mode).stdout.strip()=='查询检查通过'
        assert '布尔值被拒绝' in run(listing(206,'通过：布尔值被拒绝'),mode=mode).stdout
    flow.save(study,'practice_book.py',book.replace('return deepcopy(record)','return record.copy()'))
    assert '改查询结果影响了原备注' in run(find,1).stderr
    return dict(ids=ids,checks=bad_cases,regenerated=True,events=events,separateReports=True,
                checkCalls=['not invoked','caught','fixed'],find=['normal','optimized','shallow copy detected'])

def archives(tmp):
    manifest={}
    for stem in ('notebook-state','first-four-labs'):
        name=f'docs/public/labs/{stem}/{stem}.zip'
        raw=subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT)
        expected=base.sha256(raw).hexdigest()
        assert expected in (ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8')
        with ZipFile(BytesIO(raw)) as archive:
            assert archive.testzip() is None
            matched=[]
            for member in archive.namelist():
                if member.startswith(stem+'/labs/04-') or member.startswith(stem+'/labs/06-'):
                    path=member.split('/',1)[1]
                    assert (ROOT/path).read_bytes()==archive.read(member)
                    matched.append(path)
            assert len(matched)==(13 if stem=='notebook-state' else 9)
            archive.extractall(tmp)
            manifest[stem]=dict(sha256=expected,bytes=len(raw),matched=len(matched))
    demo=flow.save(tmp,'options_demo.py',listing(209,'import argparse'))
    assert flow.run([sys.executable,demo,'--target-rate','1.2'],tmp,status=2).stderr
    cases=[]
    for stem in manifest:
        root=tmp/stem
        script=Path('labs/04-practice-audit/audit.py')
        tests=flow.run([sys.executable,'-X','utf8','-m','unittest','discover','-s',str(script.parent),'-p','test_*.py','-v'],root)
        names=re.findall(r'^(test_\w+) ',tests.stderr,re.M)
        assert len(names)==len(set(names))==12 and 'Ran 12 tests' in tests.stderr and tests.stderr.strip().endswith('OK')
        manifest[stem]['tests']=names
        def trial(args,status=0,cwd=root):
            command=[sys.executable,'-X','utf8',os.path.relpath(root/script,cwd),*args]
            r=flow.run(command,cwd,status=status)
            if status:
                assert not r.stdout and r.stderr
                return None
            return json.loads(r.stdout)
        first=trial(['--learner','小林','--target-rate','0.9'])
        second=trial(['--learner','小林','--target-rate','0.8'])
        assert first['input_record_count']==second['input_record_count']==4
        assert first['summary']==dict(record_count=2,total_questions=20,total_correct=18,accuracy=.9,met_count=1)
        assert second['summary']==dict(first['summary'],met_count=2)
        trial(['--target-rate','hello'],2)
        trial(['--target-rate','1.2'],1)
        zero=trial(['--target-rate','0'])
        assert zero['summary']==dict(record_count=4,total_questions=40,total_correct=28,accuracy=.7,met_count=4)
        assert zero['target_rate']==0
        path=script.parent/'data/practice.jsonl'
        expected=trial([])
        assert trial([],cwd=tmp)==trial(['--input',str(path)])==expected
        trial(['--input',str(path)],1,tmp)
        config=tmp/'settings.json'
        def set_rate(value):
            config.write_text(json.dumps(dict(input=expected_path,target_rate=value)),'utf8')
        expected_path=str(Path(stem)/path)
        args=['--config',str(config)]
        set_rate(.9)
        assert trial(args)['target_rate']==.9 and trial(args+['--target-rate','0'])==zero
        set_rate(True)
        trial(args+['--target-rate','0'],1)
        cases.append(dict(bundle=stem,selected=first['summary'],met_at_eight=second['summary']['met_count'],
                          zero=zero['summary'],exitCodes=[2,1,0],invalidOverriddenConfig=1,relativeFromParent=1))
    assert manifest['notebook-state']['tests']==manifest['first-four-labs']['tests']
    return manifest,cases


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    base.prepare()
    with TemporaryDirectory(prefix='课内 复查 ') as name:
        work=Path(name)
        study=work/'llm-study'
        study.mkdir()
        result=dict(retries=retried(study),practice=files(study))
        result['packages'],result['commands']=archives(work)
    assert not Path(name).exists()
    print('7 retry paths, 5 JSONL cases, 4 log settings, 2 bundles, released')
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
