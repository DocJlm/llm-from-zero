import hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
notes=json.loads((D/'read-notes.json').read_text('utf8'))
known={**notes['full_files'],**notes['mapped_files_changes_actually_read']}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
canon={sha(S/k):k for k in known}
prior={sha(R/v['canonical']):v['canonical'] for v in notes['prior_exact_aliases'].values()}
rows=[];scopes=[];templates={}
for p in sorted((S/'hf').glob('*/*')):
 if p.name=='metadata.json':continue
 key=p.relative_to(S).as_posix();digest=sha(p)
 row={'path':key,'sha256':digest,'lines':len(p.read_text('utf8').splitlines()),'bytes':p.stat().st_size}
 if key in known:row.update(state='read',note=known[key])
 elif digest in canon:row.update(state='exact_alias',canonical=canon[digest])
 elif digest in prior:row.update(state='prior_exact_alias',canonical=prior[digest])
 else:row.update(state='unread')
 rows.append(row)
 if p.name in ['special_tokens_map.json','tokenizer_config.json']:
  row.update(state='selected_fields_read',scope='See protocol-scopes.json; full token catalog not read.')
  obj=json.loads(p.read_text('utf8'))
  values={k:v for k,v in obj.items() if k not in ['added_tokens_decoder','additional_special_tokens','extra_special_tokens','chat_template']}
  specials=[]
  for token_id,v in obj.get('added_tokens_decoder',{}).items():
   if v.get('content') in ['[IMG]','[IMG_BREAK]','[IMG_END]','[THINK]','[/THINK]','[MODEL_SETTINGS]','[/MODEL_SETTINGS]','[ARGS]','[TOOL_CALLS]','[TOOL_RESULTS]','[/TOOL_RESULTS]']:
    specials.append({'id':token_id,**v})
  t=obj.get('chat_template')
  if t:
   assert isinstance(t,str)
   h=hashlib.sha256(t.encode()).hexdigest();name='embedded-template-'+h[:16]+'.jinja'
   q=S/'scoped-derivatives'/name;q.parent.mkdir(exist_ok=True)
   if q.exists():assert q.read_text('utf8')==t
   else:q.write_text(t,'utf8')
   templates.setdefault(name,[]).append(key)
  scopes.append({'path':key,'sha256':digest,'selected_top_level_fields':values,'selected_token_entries':specials,
   'catalog_container_sizes':{k:len(obj.get(k,[])) for k in ['added_tokens_decoder','additional_special_tokens','extra_special_tokens']},
   'decoded_chat_template':name if t else None,'scope':'Only named fields/entries/template; not full token catalog reading.'})
(D/'text-inventory.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
(D/'protocol-scopes.json').write_text(json.dumps(scopes,ensure_ascii=False,indent=2)+'\n','utf8')
(D/'embedded-template-map.json').write_text(json.dumps(templates,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'unread_non_catalogs':[r for r in rows if r['state']=='unread' and not r['path'].endswith(('tokenizer_config.json','special_tokens_map.json'))], 'templates':templates},ensure_ascii=False,indent=2))
