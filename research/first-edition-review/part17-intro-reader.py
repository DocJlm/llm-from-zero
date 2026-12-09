"""Check three lessons against exact arithmetic, fresh CPU evidence and actual reader downloads."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
URL='http://127.0.0.1:4267/llm-from-zero/zh-cn'
SHOTS=ROOT/'output/playwright/part17-intro'
DOWNLOADS=[
    ['research-question','115-research-question/research-question-v1.zip','weight-reversal/weight-reversal.zip'],
    ['evidence-reading','116-evidence-reading/evidence-reading-v1.zip'],
    ['replication-target','117-replication-target/replication-target-v1.zip','linear-directions/linear-directions.zip']
]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def signed(n):
    return ('+' if n>0 else '')+str(n).replace('-','−')


def table(item):
    a,b=item['pair'].split('|')
    assert item['bits']==['A '+a,'B '+b]
    assert item['buttons']==[[bit,str(bit=='1').lower()] for pair in zip(a,b,strict=True) for bit in pair]
    diffs=[int(y)-int(x) for x,y in zip(a,b,strict=True)]
    means=[Fraction(sum(group),len(group)) for group in [diffs[:2],diffs[2:4],diffs[4:]]]
    assert item['deltas']==list(map(signed,diffs))
    assert item['parents']==list(map(signed,means))
    assert item['scores']==[signed(Fraction(sum(diffs),8)),signed(sum(means)/3)]


def check_layer(data):
    reports={n:read(HERE/f'part17-lab117/{n}.json')['cases'] for n in ('original','challenge')}
    seen=set()
    for row in data['sensitivity']:
        zero=row['adapter']=='zero'
        ref=row['ref']
        seen.add((row['input'],zero,ref))
        case,=[c for c in reports[row['input']] if c['dtype']=='float64' and c['merge_weights']
               and not c['fan_in_fan_out'] and c['zero_b_control']==zero]
        state=case['states'][0]
        if ref=='declared':
            compare,expected=state['output_comparison'],state['rounded_reference']
        else:
            variant,=[v for v in case['sensitivity_controls'] if v['reference_variant']==ref]
            compare,expected=variant['comparison'],variant['rounded_wrong_reference']
        result=row['result']
        assert result['actual']==state['output'] and result['expected']==expected
        assert result['comparison']==compare
        assert row['rows']==[f"{sum(r)} / 2" for r in compare['coordinate_pass']]
    assert len(seen)==12
    seen.clear()
    for row in data['traces']:
        dtype,merge,fan,n=row['dtype'],row['allow']=='yes',row['storage']=='transposed',row['n']
        seen.add((dtype,merge,fan,n))
        case,=[c for c in reports['original'] if c['dtype']==dtype and c['merge_weights']==merge
               and c['fan_in_fan_out']==fan and not c['zero_b_control']]
        assert row['current']==case['states'][n]
    assert len(seen)==40


def browser(cli,base,width):
    work=(base/str(width)).resolve()
    work.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    config=dict(width=width,root=URL,shots=SHOTS.as_posix(),work=work.as_posix(),downloads=DOWNLOADS,
                directions=read(HERE/'part17-lab116-audit.json')['orthonormal_cases'])
    path=work/'reader.js'
    source=Path(__file__).with_suffix('.js').read_text(encoding='utf8')
    path.write_text(source.replace('__CONFIG__',json.dumps(config)),encoding='utf8')
    cmd=['node',cli,'-s=intro17-'+str(width)]
    try:
        subprocess.run(cmd+['open',URL+'/course/17-independent-research/formulating-research-questions'],
                       check=True,capture_output=True,timeout=100)
        proc=subprocess.run(cmd+['--raw','run-code','--filename',str(path)],capture_output=True,timeout=300)
        (work/'reader.log').write_bytes(proc.stdout+b'\n'+proc.stderr)
        if proc.returncode or not proc.stdout.strip().startswith(b'{'):
            raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[:1400])
        data=json.loads(proc.stdout)
    finally:
        subprocess.run(cmd+['close'],capture_output=True,timeout=60)
    assert not data['errors'],data['errors']
    assert len(data['tables'])==37
    for item in data['tables']:
        table(item)
    check_layer(data)
    files={}
    assert data['files']==[f for _,*group in DOWNLOADS for f in group]
    for arc in data['files']:
        downloaded=work/Path(arc).name
        public=ROOT/'docs/public/labs'/arc
        assert digest(downloaded)==digest(public)==digest(ROOT/'docs/.vitepress/dist/labs'/arc)
        with ZipFile(downloaded) as z:
            assert z.testzip() is None
            files[arc]=dict(sha256=digest(downloaded),members=len(z.namelist()))
    return dict(width=width,height=900,capture_height=1900,pages=data['pages'],page_errors=data['errors'],
                keyboard=True,reset=True,document_fits=True,edited_table_observations=37,
                scroll_arrow_and_last_column=True,
                original_question_options=6,rate_options=2,orthonormal_cases=6,
                sensitivity_cases=12,trace_states=40,downloaded=files,
                captures={f:digest(SHOTS/f) for f in data['images']})


if __name__=='__main__':
    runner=Path(__file__)
    results=dict(views=[browser(sys.argv[1],Path(sys.argv[2]),w) for w in (360,1280)],
                 runner=digest(runner),actions=digest(runner.with_suffix('.js')),
                 build=read(HERE/'part17-intro-build.json')['commit'])
    runner.with_suffix('.json').write_bytes((json.dumps(results,indent=2)+'\n').encode())
    print('two browser widths, six pages each, five ZIP matches per width, all numeric checks passed')
