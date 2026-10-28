from pathlib import Path
from collections import Counter
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name;OLD=R/'.references/mistral-general-adopted-v1'
def rec(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n','utf8')
n=json.loads((D/'read-notes.json').read_text('utf8'));add=json.loads((D/'reading-addendum.json').read_text('utf8'))
for kind in ['new_full_files','new_partial_files']:n[kind].update(add[kind])
for rel,x in n['new_partial_files'].items():
 if 'ranges_to_EOF' in x:x['ranges']=[[a,b or len((S/rel).read_text('utf8').splitlines())] for a,b in x.pop('ranges_to_EOF')]
save(D/'combined-reading-observations.json',n)
sources={}
for x in json.loads((D/'acquired.json').read_text('utf8')):sources[x['path']]=x
for name in ['supplement-acquired.jsonl','extra-acquired.jsonl']:
 for line in (D/name).read_text('utf8').splitlines():
  x=json.loads(line);sources[x['path']]=x
for name,url in [('mistral-common-release.json','https://api.github.com/repos/mistralai/mistral-common/releases/latest'),('mistral-common-tag-ref.json','https://api.github.com/repos/mistralai/mistral-common/git/ref/tags/v1.13.0'),('mistral-common-tag-object.json','https://api.github.com/repos/mistralai/mistral-common/git/tags/0d3964025c915628f877e3b49b1f90cb536b55e8')]:
 p=S/name;sources[p.relative_to(R).as_posix()]={**rec(p),'url':url,'state_at_acquisition':'discovery_only'}
assert len(sources)==24
for path,x in sources.items():assert all(rec(R/path)[k]==x[k] for k in ['path','bytes','sha256'])
assert {p.relative_to(R).as_posix() for p in S.rglob('*') if p.is_file()}==set(sources)
rows=[]
def code_row(p,scope,kind,origin):
 row={**rec(p),'state':kind,'origin':origin,'total_lines':len(p.read_text('utf8').splitlines())}
 if isinstance(scope,str):row.update(observation=scope,read_lines=row['total_lines'])
 else:
  positions=set()
  for a,b in scope['ranges']:assert 1<=a<=b<=row['total_lines'];positions.update(range(a,b+1))
  row.update(observation=scope['observation'],ranges=scope['ranges'],read_lines=len(positions))
 return row
for rel,note in n['full_reused_files'].items():rows.append(code_row(OLD/rel,note,'full_code_read','previously_acquired_unread_snapshot'))
for rel,scope in n['partial_reused_files'].items():rows.append(code_row(OLD/rel,scope,'scoped_code_read','previously_acquired_unread_snapshot'))
for rel,note in n['new_full_files'].items():rows.append(code_row(S/rel,note,'full_code_read','new_snapshot'))
for rel,scope in n['new_partial_files'].items():rows.append(code_row(S/rel,scope,'scoped_code_read','new_snapshot'))
license_map=json.loads((D/'license-map.json').read_text('utf8'));canon=(R/license_map['canonical']).read_text('utf8').splitlines();target=(R/license_map['target']).read_text('utf8').splitlines();rebuilt=[]
for tag,i,j,k,l in license_map['opcodes']:rebuilt.extend(canon[i:j] if tag=='equal' else target[k:l])
assert rebuilt==target and len(target)==201
rows.append({**rec(S/'mistral-common/LICENSE'),'state':'shared_license_mapped_changes_read','target_lines':201,'shared_lines':200,'changed_lines':1,'observation':add['license_mapping']['observation']})
token=n['selected_native_tokenizer'];rows.append({**rec(S/token['path']),'state':'selected_native_tokenizer_fields_read','scope':token['scope'],'observation':token['observation']})
for name in ['mistral-common-release.json','mistral-common-tag-ref.json','mistral-common-tag-object.json']:
 rows.append({**rec(S/name),'state':'discovery_metadata_fields_used','observation':'release/tag身份链固定到df71fdd0；只读版本/时间/commit字段，不计正文通读。'})
assert len(rows)==30
for i,x in enumerate(rows,1):x['id']=f'MGB-{i:03d}';x['date']='2026-10-29'
journal=R/f'research/reading/{D.name}.jsonl';journal.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),'utf8')
counts={'journal_records':len(rows),'states':dict(Counter(x['state'] for x in rows)),'full_code_files':sum(x['state']=='full_code_read' for x in rows),'full_code_lines':sum(x.get('read_lines',0) for x in rows if x['state']=='full_code_read'),'scoped_code_files':sum(x['state']=='scoped_code_read' for x in rows),'scoped_code_lines':sum(x.get('read_lines',0) for x in rows if x['state']=='scoped_code_read'),'new_physical_sources':24,'reused_previously_unread_sources':6,'new_papers':0,'Datawhale_full_read_credit':0,'full_vocab_read_credit':0,'ordinary_vocab_entries_not_read':130072,'new_static_images_viewed':0,'new_audio_listening':0}
save(D/'reading-counts.json',counts)
save(R/f'research/manifests/{D.name}.json',{'sources':list(sources.values()),'reused_previously_unread_snapshots':[rec(OLD/k) for k in [*n['full_reused_files'],*n['partial_reused_files']]],'reading_journal':rec(journal),'counts':counts,'source_snapshots_committed':False,'scope':'bounded static paths and CPU probes, not full backend/codec/weights validation'})
print(json.dumps(counts,ensure_ascii=False))
