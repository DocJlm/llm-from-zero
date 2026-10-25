from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
R=Path(__file__).resolve().parents[2]; D=Path(__file__).parent; L=R/'labs/157-warehouse-route'
sys.path.insert(0,str(L))
from route_io import read_jsonl, write_jsonl, write_json
from independent_score import score
from route_data import generate
temp=Path(tempfile.mkdtemp(prefix='llm-warehouse-route-v1-'))
external=temp/'standalone-scorer';external.mkdir()
files=['route_io.py','independent_score.py','score_cli.py']
for name in files:shutil.copyfile(L/name,external/name)
license_path=R/'LICENSE.md';assert license_path.is_file()
shutil.copyfile(license_path,external/'LICENSE')
readme='''# 原创仓库路线独立评分包 v1

仅需Python标准库。输入/响应由调用者提供，不含隐藏真值或权重。
python -B score_cli.py --inputs inputs.jsonl --responses responses.jsonl --out score.json

公开格式与完整语义说明见主仓库labs/157-warehouse-route/README.md。
缺失/失败保留总分母；重复/未知身份使总率为null；不执行响应中的代码。
来源：DocJlm/llm-from-zero；原创文件无上游代码复制，CC-BY-NC-SA-4.0见LICENSE。
本包用于有限任务评分，不是语言模型或Seed/VAPO复现。
'''
(external/'README.md').write_text(readme,encoding='utf8',newline='\n')
write_json(external/'SOURCE-MANIFEST.json',{'files':[{'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
             for p in sorted(external.iterdir())]})
bundle=L/'packages'/'warehouse-score-v1.zip';bundle.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(external.iterdir()):
        entry=zipfile.ZipInfo(p.name,date_time=(2026,10,26,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(entry,p.read_bytes())
unpacked=temp/'new-directory-without-project';unpacked.mkdir()
with zipfile.ZipFile(bundle) as z:
    assert all('/' not in n and '\\' not in n and n not in ('.','..') for n in z.namelist())
    z.extractall(unpacked)
for p in external.iterdir():assert (unpacked/p.name).read_bytes()==p.read_bytes()
tasks=read_jsonl(L/'data-v1/diagnostic/test/inputs.jsonl')
all_responses=read_jsonl(L/'baselines-v1/test/planner-responses.jsonl');ids={t['id'] for t in tasks}
responses=[r for r in all_responses if r['id'] in ids];expected=score(tasks,responses)
env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1'
results=[]
for label,renamed in [('original',False),('renamed',True)]:
    ts=[dict(t,id='external-'+str(i)) if renamed else t for i,t in enumerate(tasks)]
    rs=[dict(r,id='external-'+str(i)) if renamed else r for i,r in enumerate(responses)]
    write_jsonl(temp/(label+'-inputs.jsonl'),ts);write_jsonl(temp/(label+'-responses.jsonl'),rs)
    output=temp/(label+'-score.json')
    command=[sys.executable,'-B','-E','-s',str(unpacked/'score_cli.py'),'--inputs',str(temp/(label+'-inputs.jsonl')),
             '--responses',str(temp/(label+'-responses.jsonl')),'--out',str(output)]
    run=subprocess.run(command,cwd=unpacked,env=env,text=True,encoding='utf8',capture_output=True)
    assert run.returncode==0,(run.stdout,run.stderr)
    actual=json.loads(output.read_text(encoding='utf8'))
    normalized=dict(actual,details=[dict(row,id=tasks[i]['id']) for i,row in enumerate(actual['details'])])
    assert normalized==expected
    results.append({'label':label,'exit_code':run.returncode,'tasks':len(ts),'full_result_matches':True})
# Actual entrypoint import origin probe in a separate process with no project PYTHONPATH.
probe=subprocess.run([sys.executable,'-B','-E','-s','-c','import route_io, independent_score; print(route_io.__file__); print(independent_score.__file__)'],
                     cwd=unpacked,env=env,capture_output=True,text=True,encoding='utf8',check=True)
assert all(str(unpacked) in s for s in probe.stdout.splitlines())
# Fresh generation in a different directory must match all original artifacts byte for byte.
regenerated=temp/'regenerated';generate(regenerated,17)
original=L/'data-v1';names=[p.relative_to(original) for p in original.rglob('*') if p.is_file()]
assert sorted(names)==sorted(p.relative_to(regenerated) for p in regenerated.rglob('*') if p.is_file())
for rel in names:assert (original/rel).read_bytes()==(regenerated/rel).read_bytes(),str(rel)
write_json(D/'portable-check.json',{'external_root':str(temp),'package':str(bundle.relative_to(R)),
    'package_members':len(list(external.iterdir())),'package_bytes':bundle.stat().st_size,
    'package_sha256':hashlib.sha256(bundle.read_bytes()).hexdigest(),'scoring_runs':results,
    'imports':probe.stdout.splitlines(),'regenerated_equal_files':len(names),'model_calls':0,
    'external_directory_retained':True})
print({'package_members':len(list(external.iterdir())),'portable_tasks':len(tasks),'regenerated_equal_files':len(names)})
