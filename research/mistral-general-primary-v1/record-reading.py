from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name;N=D.name
def read(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
acquired=[json.loads(line) for name in ['acquired.jsonl','model-docs-acquired.jsonl'] for line in (D/name).read_text('utf8').splitlines()]
by_name={x['name']:x for x in acquired};notes=read(D/'text-observations.json');images=read(D/'image-observations.json')
assert len(by_name)==28 and len(notes['full_visible_texts'])==26 and len(images)==58
rows=[]
for name,observation in notes['full_visible_texts'].items():
 p=S/(name+'-visible.txt');lines=p.read_text('utf8').splitlines();meta=by_name[name]
 assert len(lines)==meta['text_lines']
 rows.append(dict(rec(p),id=name,url=meta['url'],state='visible_text_full_read',ranges=[[1,len(lines)]],
  observation=observation,scope_exclusions=notes['not_read_by_text_extraction'],new_full_report_credit=0))
name='changelog';p=S/(name+'-visible.txt');lines=p.read_text('utf8').splitlines()
hits=[i for i,x in enumerate(lines) if any(k in x for k in ['Mistral Small','Mistral Medium','Mistral Large'])]
selected=sorted({j+1 for i in hits for j in range(max(0,i-4),min(len(lines),i+7))});ranges=[]
for line in selected:
 if ranges and line==ranges[-1][1]+1:ranges[-1][1]=line
 else:ranges.append([line,line])
rows.append(dict(rec(p),id=name,url=by_name[name]['url'],state='partial_visible_text_read',ranges=ranges,
 actual_lines=len(selected),total_lines=len(lines),observation=notes['partial_texts'][name],new_full_report_credit=0))
name='mistral3-refresh';p=S/(name+'-visible.txt');previous=R/notes['byte_identical_mapped'][name]
assert p.read_bytes()==previous.read_bytes()
rows.append(dict(rec(p),id=name,url=by_name[name]['url'],state='byte_identical_scope_inherited',mapped_source=rec(previous),
 mapped_reading_record='research/reading/mistral-successors-primary-v1.jsonl',mapped_lines=123,new_reading_credit=0,
 observation='联合Large3/Ministral3博客可见文本与已读123行字节相同，继承原范围；未因此获得新报告/实现信用。'))
image_sources=[json.loads(x) for x in (D/'images-acquired.jsonl').read_text('utf8').splitlines()]
by_file={Path(x['path']).name:x for x in image_sources};assert set(images)==set(by_file)
for filename,observation in images.items():
 source=by_file[filename];p=R/source['path'];assert rec(p)['sha256']==source['sha256']
 rows.append(dict(rec(p),id='image-'+filename,url=source['url'],state='original_static_image_viewed',observation=observation,
  scope='Image pixels and readable captions, not an executed model or dynamic media.'))
aliases=[x for x in read(D/'image-mapping.json')['placements'] if x['same_url_alias']]
assert len(aliases)==4
for x in aliases:
 rows.append({'id':f"alias-{x['page']}-{x['image_index']}",'state':'same_URL_image_alias',
  'mapped_source':rec(R/x['path']),'new_image_view_credit':0,'observation':'重复出现的原图映射到已实际查看的相同资源；不重复计独立图或评测。'})
assert len(rows)==90 and len({x['id'] for x in rows})==90
journal=R/f'research/reading/{N}.jsonl'
with journal.open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')

overview=(S/'overview-visible.txt').read_text('utf8').splitlines();docs=[]
names=['small32-docs','medium31-docs']+[x['name'] for x in acquired if x['name'].startswith('doc-')]
for name in sorted(names):
 p=S/(name+'-visible.txt');lines=p.read_text('utf8').splitlines();title=lines[0].split(' - Mistral AI')[0]
 date=next(x for x in lines if re.fullmatch(r'[A-Z][a-z]+ \d{1,2}, \d{4}',x))
 state=next(x for x in lines if x in {'Retired','Deprecated','GA','Public Preview'})
 i=lines.index(state);label=lines[i+1];v=lines[lines.index('v',i)+1]
 endpoint=next(x for x in lines if re.fullmatch(r'(labs-)?mistral-[a-z0-9-]+',x))
 context=next(x for x in lines[lines.index('Context')+1:] if x!='i')
 entry={'model':title,'source':rec(p),'url':by_name[name]['url'],'card_date':date,'version_label':v,
  'API':endpoint,'context_label':context,'card_status':state,'license_or_product_label':label,'license_text_read':False}
 positions=[i for i,x in enumerate(overview) if x==title and i>=225]
 if positions:
  j=positions[0];entry['overview_lifecycle_row']=overview[j:j+7];entry['overview_line_range']=[j+1,j+7]
 entry['adopted_config_read']=False;docs.append(entry)
assert len(docs)==16 and len({x['API'] for x in docs})==16
save(D/'version-matrix.json',{'snapshot_date':'2026-10-28','rows':docs,
 'boundary':'API card metadata only; labels do not prove a license text, download, implementation or hardware benchmark.'})
frames=read(S/'large4-links.json')['iframes'];unique=sorted({x['src'] for x in frames})
save(D/'embedded-scope.json',{'placements':len(frames),'unique_embeds':len(unique),'rows':[{'url':u,'state':'not_operated_or_viewed','reason':'演示动态过程未采用为模型证据；本批只读静态原文与图。'} for u in unique],
 'Small31_missing_sections':['Text instruct benchmarks','Multimodal Instruct Benchmarks','Multilingual','Long Context','All pretrain'],
 'Small4_output_length_figure':'Narrative references it; not present among the two current content figures.'})
counts={'journal_records':len(rows),'full_visible_texts':26,'full_visible_lines':sum(x['ranges'][0][1] for x in rows if x['state']=='visible_text_full_read'),
 'partial_text_files':1,'partial_lines':len(selected),'partial_ranges':ranges,'mapped_visible_texts':1,'mapped_visible_lines':123,
 'static_images_viewed':58,'image_placements':62,'same_URL_image_aliases':4,'API_version_rows':16,
 'embedded_placements_unread':5,'unique_embeds_unread':4,'new_full_reports':0,'Datawhale_credit':0,
 'primary_source_files':len([p for p in S.rglob('*') if p.is_file()]),'source_files_committed':False}
assert counts['full_visible_lines']==2301 and counts['primary_source_files']==142
save(D/'reading-counts.json',counts);print(json.dumps(counts))
