"""Inspect a labelled browser session and compare every displayed proof and diagnostic with Lab166."""
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
label,cli=sys.argv[1:]
assert label in ('browser','controls')
code=(HERE/('check-'+label+'.js')).read_text('utf8')
proc=subprocess.run(['node',cli,'-s=proofpages','run-code',code],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
log=proc.stdout.decode('utf8',errors='replace')
(ROOT/'.references/proof-pages-v1'/(label+'-cli.log')).write_bytes(log.encode())
if proc.returncode or '### Error' in log or '### Result\n' not in log:
    print(log[:3200])
    raise SystemExit(proc.returncode or 1)
data,_=json.JSONDecoder().raw_decode(log.split('### Result\n',1)[1].lstrip())
if label=='controls':
    lab=ROOT/'labs/166-proof-contract'
    rows=json.loads((lab/'reference/result.json').read_bytes())['results']
    expected={(r['candidate'],r['allow_negation']):(i,r) for i,r in enumerate(rows,1)}
    assert len(expected)==len(data['cases'])==10
    verdicts={'accepted':'通过核验','rejected':'核验拒绝','compile_error':'编译失败'}
    verified=[]
    for item in data['cases']:
        i,row=expected.pop((item['candidate'],item['negation']))
        assert item['headline']==verdicts[row['verdict']]
        suffix='核验器未运行' if row['verifier_exit'] is None else f"核验退出码 {row['verifier_exit']}"
        assert item['codes']==f"编译退出码 {row['compile_exit']} · "+suffix
        assert item['target'].endswith('n + 1。' if row['target']=='FalseRequirement' else 'n + 2。')
        paths=[lab/'examples'/(row[key]+'.lean') for key in ('target','candidate')]
        paths.append(lab/'reference/logs'/f"{i:02d}-{row['candidate']}.txt")
        assert len(item['content'])==len(paths)
        for content,path in zip(item['content'],paths):
            assert content.replace('\r\n','\n').rstrip()==path.read_text('utf8').rstrip(),path.name
        verified.append({k:v for k,v in item.items() if k!='content'} | {'checked_files':[p.name for p in paths]})
    data['cases']=verified
(HERE/(label+'.json')).write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
print({k:len(v) if isinstance(v,list) else v for k,v in data.items()})
