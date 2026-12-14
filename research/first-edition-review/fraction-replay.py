"""Pair the archived three-function CPU trace with Lab63's actual answer parser."""
from fractions import Fraction
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from part17_reader_zip import ROOT,digest,read

LAB=ROOT/'labs/63-answer-verifiers'
ARCHIVE=ROOT/'docs/public/labs/reinforcement-experiments/reinforcement-experiments.zip'
RECEIPT=ROOT/'research/manifests/self-qwen3-checks-20261214.json'
TARGET=ROOT/'docs/.vitepress/theme/data/fraction-rewards.json'


def replay():
    assert __debug__
    assert digest(ARCHIVE)=='0e0e6c1195612adb68a2fad02d448e83a228fa6c903ebbab21d2833d96ac9424'
    with ZipFile(ARCHIVE) as z:
        for name in ['checker.py','fixtures.json']:
            assert z.read('reinforcement-experiments/labs/63-answer-verifiers/'+name)==(LAB/name).read_bytes()
    sys.path.insert(0,str(LAB))
    import checker
    assert Path(checker.__file__).resolve()==LAB/'checker.py'
    fixture=read(LAB/'fixtures.json')
    task,=[r for r in fixture['tasks'] if r['id']=='sum']
    assert task['gold']=='4' and task['atol']==task['rtol']=='0'
    assert digest(RECEIPT)=='8c936eb2d760bee5bda652fc0d725626da5da16f0415b6746a7ebec1f03f0aab'
    record=read(RECEIPT)
    assert digest(ROOT/'research/reading/self-qwen3-checks-20261214.py')==record['script']
    rewards=record['evidence']['rewards']
    assert rewards['functions']==['match_format_approximately','check_answer','check_numbers']
    rows=[]
    for item in rewards['illustrative_sums']:
        if item['gold']!=task['gold']:
            continue
        field=item['field']
        capture=item['numeric_capture']
        assert field.startswith(capture)
        lab=checker.grade(task,'答案：'+field,fixture['contract'])
        values=[float(Fraction(lab['reward'][k])) for k in ('format','correctness','total')]
        assert round(sum(values[:2]),8)==values[2]
        assert item['sum']==sum(item['parts'])
        rows.append(dict(field=field,first=capture,parts=item['parts'],sum=item['sum'],
                         state=lab['status'],value=lab.get('value'),lab=values))
    assert [r['field'] for r in rows]==['8/2','4/2','4/0','4','4.0','5','4e1','4/1']
    assert [r['value'] for r in rows]==['4','2',None,'4','4','5',None,'4']
    assert [r['lab'][2] for r in rows]==[1.1,.1,0,1.1,1.1,.1,0,1.1]
    return (json.dumps(rows,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()


if __name__=='__main__':
    raw=replay()
    if sys.argv[1:]==['--create']:
        with TARGET.open('xb') as dst:
            dst.write(raw)
    else:
        assert len(sys.argv)==1
    assert TARGET.read_bytes()==raw
    print('Lab63 + three rewards',len(json.loads(raw)),digest(TARGET))
