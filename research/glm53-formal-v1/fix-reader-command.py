from pathlib import Path
import hashlib,json,re,shlex,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
a='在仓库根目录，用Python 3运行：';b='在解压后的lab134目录，用Python 3运行：'
old='python -B -X utf8 labs/134-sao-credit/run.py --out labs/runs/my-sao-credit'
new='python -B -X utf8 run.py --out my-sao-credit'
p=R/'docs/zh-cn/labs/sao-credit.md';raw=p.read_bytes();(D/'before-question-fix/docs/zh-cn/labs').mkdir(parents=True,exist_ok=True)
(D/'before-question-fix/docs/zh-cn/labs/sao-credit.md').write_bytes(raw)
s=raw.decode();assert s.count(old)==1 and s.count(a)==1
p.write_bytes(s.replace(a,b).replace(old,new).encode())
public=R/'docs/public/labs/134-sao-credit';p=public/'sao-credit-v1.zip'
(D/'prior-packages/sao-credit-before-command-fix.zip').write_bytes(p.read_bytes())
with zipfile.ZipFile(p) as z:entries=[(i,z.read(i)) for i in z.infolist()]
data={i.filename:raw for i,raw in entries};key='lab134/README.md';s=data[key].decode()
assert s.count(a)==1 and s.count(old)==1;data[key]=s.replace(a,b).replace(old,new).encode()
m=json.loads(data['lab134/MANIFEST.json']);next(r for r in m['files'] if r['member']==key)['member_sha256']=hashlib.sha256(data[key]).hexdigest()
data['lab134/MANIFEST.json']=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode()
with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for i,_ in entries:z.writestr(i,data[i.filename])
(public/'SHA256SUMS.txt').write_bytes(''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+x.name+'\n' for x in sorted(public.iterdir()) if x.name!='SHA256SUMS.txt').encode())
assets=json.loads((D/'public-assets.json').read_bytes())
for row in assets:
 p0=R/row['path'];row['sha256']=hashlib.sha256(p0.read_bytes()).hexdigest();row['bytes']=p0.stat().st_size
(D/'public-assets.json').write_bytes((json.dumps(assets,ensure_ascii=False,indent=2)+'\n').encode())
tmp=Path(tempfile.mkdtemp(prefix='正式Lab134 按说明运行 '))
with zipfile.ZipFile(p) as z:
 for member in z.namelist():assert (tmp/member).resolve().is_relative_to(tmp.resolve())
 z.extractall(tmp)
actual=(tmp/'lab134/README.md').read_text(encoding='utf-8')
line=next(line.strip() for line in actual.splitlines() if line.strip().startswith('python -B '))
assert line==new and line in (R/'docs/zh-cn/labs/sao-credit.md').read_text(encoding='utf-8')
cmd=[sys.executable,*shlex.split(line)[1:]]
proc=subprocess.run(cmd,cwd=tmp/'lab134',capture_output=True)
(D/'reader-command-final.stdout.bin').write_bytes(proc.stdout);(D/'reader-command-final.stderr.bin').write_bytes(proc.stderr);assert proc.returncode==0
assert (tmp/'lab134/my-sao-credit/results.json').read_bytes()==(R/'labs/134-sao-credit/cpu-run-v1/results.json').read_bytes()
report={'published_command':line,'executed_command':cmd,'page_and_package_instructions_match':True,'cwd':str(tmp/'lab134'),
 'exit_code':0,'original_result_bytes_identical':True,'package':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,
 'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'additional_standard_library_run':1,'new_backward_or_training':0}
(D/'reader-command-final.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report,ensure_ascii=False))
