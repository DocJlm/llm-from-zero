from pathlib import Path
from urllib.parse import unquote
import ast,hashlib,json,re,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='5aa95f3534049ef094e684c92171283f0ce2e2e4'
def read(rel):return json.loads((R/rel).read_bytes())
def check(rows):
    for x in rows:
        raw=(R/x['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(raw)==x['bytes']
    return len(rows)
summary=read(f'research/{N}/production-summary.json');evidence=read(f'research/{N}/final-evidence.json')
assert summary['formal_content']==386 and summary['navigation']==7 and not summary['whole_goal_complete']
assert check(read(f'research/{N}/formal-lock.json')['files'])==14
assert check(read(f'research/{N}/screenshot-lock.json')['files'])==97
assert check(read(f'research/{N}/lab-preservation.json'))==105
m=read(f'research/manifests/{N}.json');assert m['formal_files']==evidence['final_source_files'];check(m['reference_data'])
assert read('research/seed-prover-formal-acceptance-v1.json')['summary']==summary
assert summary['final_build']=='build-v3' and all(x['exit_code']==0 for x in summary['builds'])
assert summary['screenshots_actually_viewed']==26 and summary['actual_anchor_navigations']==4
assert read(f'research/{N}/visual-review.json')['passed']
assert read(f'research/{N}/seal-v1.status.json')['exit_code']==0
assert read(f'research/{N}/runtime-closure.json')['preview_closed']
sock=socket.socket();sock.settimeout(2);code=sock.connect_ex(('127.0.0.1',4224));sock.close();assert code!=0
assert "Browser 'proofformal' closed" in (D/'browser-close-v1.log').read_text('utf-8')
assert not (R/'docs/.vitepress/.temp').exists()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();new=(R/rel).read_bytes();at=old.index(b'\n')+1
    assert new.startswith(old[:at]) and new.endswith(old[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
for rel in ['docs/zh-cn/course/11-reinforcement/answer-verifiers.md','docs/zh-cn/course/11-reinforcement/test-time-compute.md']:
    assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
old_index=(D/'before/docs/.vitepress/theme/index.js').read_bytes();new_index=(R/'docs/.vitepress/theme/index.js').read_bytes()
nl=b'\r\n' if b'\r\n' in old_index else b'\n'
addition=nl+b"    app.component('ProofDependencyLab', defineAsyncComponent(() => import('./components/ProofDependencyLab.vue')))"+nl+b"    app.component('ProofBudgetLab', defineAsyncComponent(() => import('./components/ProofBudgetLab.vue')))"
assert new_index.count(addition)==1 and new_index.replace(addition,b'')==old_index
def parts(raw):
    t=raw.decode('utf-8');pos=t.index('"family": "Seed"');start=t.rfind('{',0,pos)
    value,length=json.JSONDecoder().raw_decode(t[start:]);return t[:start],value,t[start+length:]
a,old,b=parts((D/'before/research/model-source-inbox.json').read_bytes())
c,new,e=parts((R/'research/model-source-inbox.json').read_bytes());assert a==c and b==e
for key in old:
    if key not in ['state','next','entries','reading_records']:assert old[key]==new[key],key
assert new['reading_records']==old['reading_records']+[f'reading/{N}.md']
for entry in old['entries']:
    current=next(x for x in new['entries'] if x['name']==entry['name'])
    if entry['name']!='Seed-Prover与形式化数学':assert entry==current
    else:
        for key in entry:
            if key not in ['state','next']:assert entry[key]==current[key],key
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/index.js',
 'docs/zh-cn/course/11-reinforcement/answer-verifiers.md','docs/zh-cn/course/11-reinforcement/test-time-compute.md'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines());assert changed==allowed,changed
assert len(list((R/'docs/zh-cn').rglob('*.md')))==393
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
oldcat={x['id']:x for x in json.loads(subprocess.check_output(['git','show',BASE+':docs/.vitepress/theme/data/catalog.json'],cwd=R))}
newcat={x['id']:x for x in read('docs/.vitepress/theme/data/catalog.json')}
assert len(oldcat)==390 and len(newcat)==393 and all(newcat[k]==v for k,v in oldcat.items())
links=0
for p in [D/'adoption-next.md',R/f'research/reading/{N}.md']:
    text=p.read_text('utf-8');assert '\ufffd' not in text
    for href in re.findall(r'\]\(([^)]+)\)',text):
        if href.startswith(('http:','https:','#')):continue
        assert (p.parent/unquote(href.split('#')[0])).is_file(),(p,href);links+=1
for p in D.glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
assert '### Error' in (D/'browser-goto-v1.log').read_text('utf-8')
assert '3168.28125' in (D/'browser-clean-v1.log').read_text('utf-8')
assert read(f'research/{N}/browser-repaired-review-v1.json')['fonts']['widget']=='22px'
assert read(f'research/{N}/browser-anchor-final-v1.json')['actual_anchor_navigations']==4
out={'passed':True,'formal_content':386,'navigation':7,'formal_markdown':393,'new_pages':3,
 'tests':448,'strict_formulas':5,'local_links':13,'maintenance_links':links,
 'proof_browser_states':26,'budget_browser_prefixes':412,'layout_combinations':24,
 'answers':18,'actual_anchor_navigations':4,'protected_lab_files':105,'source_records_rehashed_at_final_evidence':349,
 'formal_locked_files':14,'screenshots_locked':97,'screenshots_actually_viewed':26,
 'old_catalog_entries_unchanged':390,'history_bytes_preserved':True,'other_family_and_Seed_entries_preserved':True,
 'preview_and_browser_closed':True,'initial_failures_and_repairs_preserved':True,
 'large_chunk_gate_pending':True,'new_paper_credit':0,'new_Datawhale_credit':0,
 'Lean_compilations':0,'model_calls':0,'training_runs':0,'public_release':False,'whole_goal_complete':False,
 'expected_tracked_changes':sorted(changed)}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
