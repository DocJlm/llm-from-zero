"""Drive an existing local production preview with Playwright CLI, then grade the returned DOM values."""
import argparse
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SCRATCH=ROOT/'.references/part05-06-review'
ENTRY='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/05-text-language/unicode-and-utf8'


def visit(cli, script):
    cmd=['node',cli,'-s=part56review']
    subprocess.run([*cmd,'open',ENTRY],cwd=ROOT,check=True,capture_output=True,timeout=90)
    code=(HERE/script).read_text('utf8').replace('ARTIFACT_DIR',json.dumps(SCRATCH.as_posix()))
    result=subprocess.run([*cmd,'run-code',code],cwd=ROOT,capture_output=True,timeout=520)
    content=result.stdout.decode('utf8','replace').replace('\r\n','\n')
    (SCRATCH/(Path(script).stem+'.log')).write_bytes(content.encode())
    if result.returncode or '### Error' in content or '### Result\n' not in content:
        raise RuntimeError(content[:1400])
    return json.JSONDecoder().raw_decode(content.split('### Result\n')[1].lstrip())[0]


def verify(ui,expected):
    bpe={v['id']:v for v in expected['parts'][0]['checks']['bpe']}
    samplers={(v['temperature'],v['k'],v['p']):v for v in expected['sampling']}
    attention={(v['mode'],v['changed']):v['values'] for v in expected['parts'][1]['checks']['attention']}
    for width in [390,1280]:
        for section,count in [('bpe',21),('sampling',75),('attention',18)]:
            assert sum(v['width']==width for v in ui[section])==count
    for row in ui['bpe']:
        truth=bpe[row['id']]
        assert row['steps']==truth['steps'][:row['round']+1]
        escaped=json.dumps(truth['text'],ensure_ascii=False)
        assert row['status']==f"输出 {len(row['steps'][-1])} 个编号，还原原文为 {escaped}。"
    for row in ui['sampling']:
        truth=samplers[row['temperature'],row['k'],row['p']]
        assert row['choices']==truth['draws'],row
        assert all(abs(seen-100*p)<=.005001 for seen,p in zip(row['probabilities'],truth['probabilities'],strict=True))
    for row in ui['attention']:
        truth=attention[row['mode'],row['changed']]
        q=row['q']
        assert all(abs(x-y)<=.000000501 for x,y in zip(row['result'],truth['output'][q],strict=True))
        for j,(score,weight) in enumerate(row['rows']):
            if truth['allowed'][q][j]:
                assert abs(float(score)-truth['scaled_scores'][q][j])<=.000501
            else:
                assert score=='被挡住'
            assert abs(float(weight.removesuffix('%'))-100*truth['weights'][q][j])<=.000501
    assert set(ui['downloads'])=={'text-language.zip','transformer-basics.zip'} and not ui['errors']


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('cli')
    args=parser.parse_args()
    SCRATCH.mkdir(parents=True,exist_ok=True)
    try:
        nav=visit(args.cli,'course-navigation.js')
        ui=visit(args.cli,'parts05-06-controls.js')
        verify(ui,json.loads((HERE/'parts05-06-replay.json').read_bytes()))
        assert len(nav['pages'])==24 and not nav['errors']
        for mobile,desktop in zip(nav['pages'][:12],nav['pages'][12:],strict=True):
            assert mobile['number']==desktop['number'] and mobile['details']==desktop['details']
        result=dict(pages=nav['pages'],bpe_states=len(ui['bpe']),sampling_filter_states=len(ui['sampling']),
                    sampling_draws=sum(len(r['choices']) for r in ui['sampling']),attention_rows=len(ui['attention']),
                    downloaded=ui['downloads'],errors=[])
        (HERE/'parts05-06-browser.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
        print({k:v for k,v in result.items() if k!='pages'})
    finally:
        subprocess.run(['node',args.cli,'-s=part56review','close'],cwd=ROOT,capture_output=True,timeout=45)
