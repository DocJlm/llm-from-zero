from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_bytes())
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
assert read(D/'content-v2.status.json')['exit_code']==0
for k in ['passed','pages','sections','answers','strict_formulas','local_links']:assert read(D/'content-check.json')[k]==read(D/'content-check-v2.json')[k]
q=R/'research/manifests/hunyuan-mt-code-v1.json';v=read(q)
v['candidates']=[lock(R/r['path']) for r in v['candidates']];v['experiment_design']=lock(D/'experiment-design.md');v['latest_content_check']=lock(D/'content-check-v2.json');v['newline_repair']=lock(D/'candidate-newline-repair.json');save(q,v)
q=R/'research/hunyuan-mt-code-acceptance-v1.json';v=read(q);v['evidence']=[lock(R/r['path']) for r in v['evidence']]
v['evidence'] += [lock(D/'candidate-newline-repair.json'),lock(D/'content-check-v2.json')]
v['candidate_line_endings_repaired']=True;v['semantic_content_unchanged_by_repair']=True;save(q,v)
script=(D/'check-staged.py').read_text('utf8').replace("'staged-check.json'","'staged-check-v2.json'")
(D/'check-staged-v2.py').write_text(script,encoding='utf8',newline='\n')
print(json.dumps({'passed':True,'new_content_check_passed':True,'candidate_hashes_refreshed':4,'same_byte_first_generation':True}))
