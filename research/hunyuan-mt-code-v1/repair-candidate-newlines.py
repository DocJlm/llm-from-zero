from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;B=D/'before-newlines';B.mkdir(exist_ok=False)
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def read(p):return json.loads(p.read_bytes())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
oldhead=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
initial=subprocess.run(['git','diff',oldhead+'^',oldhead,'--check','--','research/hunyuan-mt-code-v1/candidates'],cwd=R,capture_output=True)
rows=[]
for p in list(sorted((D/'candidates').glob('*.md')))+[D/'experiment-design.md']:
    original=p.read_bytes();q=B/p.relative_to(D);q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(original)
    normalized=original.replace(b'\r\n',b'\n');assert normalized.decode().splitlines()==original.decode().splitlines()
    before=lock(p);p.write_bytes(normalized);rows.append({'before':before,'after':lock(p),'snapshot':lock(q),'semantic_text_unchanged':True})
assert (D/'candidates/hunyuan-mt1.md').read_bytes()==(R/'research/hunyuan-mt-primary-v1/candidates/hunyuan-mt1.md').read_bytes()
for src,name in [(R/'research/manifests/hunyuan-mt-code-v1.json','manifest.json'),(R/'research/hunyuan-mt-code-acceptance-v1.json','acceptance.json'),(D/'candidate-revisions.json','candidate-revisions.json')]:
    (B/name).write_bytes(src.read_bytes())
revisions=read(D/'candidate-revisions.json')
for row in revisions['candidates']:row['new_sha256']=lock(D/'candidates'/row['name'])['sha256']
revisions['newline_repair_after_commit']=oldhead;save(D/'candidate-revisions.json',revisions)
script=(D/'check-content.mjs').read_text('utf8').replace("'content-check.json'","'content-check-v2.json'")
(D/'check-content-v2.mjs').write_text(script,encoding='utf8',newline='\n')
save(D/'candidate-newline-repair.json',{'passed':True,'base_commit':oldhead,'initial_whitespace_check_exit':initial.returncode,'initial_warning_count':initial.stdout.count(b'trailing whitespace'),'cause':'Path.write_text default Windows newline plus repository -text attributes','semantic_text_unchanged':True,'unchanged_first_generation_candidate_now_byte_identical':True,'rows':rows})
print(json.dumps({'passed':True,'semantic_text_unchanged':True,'files':len(rows),'initial_whitespace_exit':initial.returncode}))
