from acquire import *
import re,urllib.parse
primary=json.loads((D/'acquisition-primary.json').read_bytes());targets=[]
for n in ['Hy3-preview','Hy3']:
 h=primary['repositories'][n]['revision'];repo=primary['repositories'][n]['repo'];tree=json.loads((C/n/'tree.json').read_bytes())
 for row in tree['tree']:
  p=row['path']
  if row['type']=='blob' and (p.startswith('assets/') or p.endswith('README.md') or p.endswith('README_CN.md')) and not (C/n/p).exists():targets.append((n+'/'+p,'https://raw.githubusercontent.com/'+repo+'/'+h+'/'+p))
names=['Hy3-preview','Hy3-preview-Base','Hy3','Hy3-FP8']
targets.extend([('hf/'+n+'/metadata.json','https://huggingface.co/api/models/tencent/'+n) for n in names])
rows=batch(targets);save('acquisition-details-v1.json',rows)
targets=[]
for n in names:
 p=C/'hf'/n/'metadata.json'
 if not p.exists():continue
 obj=json.loads(p.read_bytes());h=obj['sha'];files={x['rfilename'] for x in obj['siblings']}
 for f in ['config.json','generation_config.json','README.md','tokenizer_config.json','special_tokens_map.json','chat_template.jinja','LICENSE']:
  if f in files:targets.append(('hf/'+n+'/'+f,'https://huggingface.co/tencent/'+n+'/resolve/'+h+'/'+urllib.parse.quote(f)))
save('acquisition-hf-v1.json',batch(targets))
public=json.loads((C/'official/public-list.json').read_bytes());meta=[]
for x in public['data']['list']:
 if x.get('customUrl') not in ['hy3-preview','hy3','hy4-preview']:continue
 p=C/'official'/(x['customUrl']+'-content.md');p.write_text(x['content'],encoding='utf8',newline='\n')
 meta.append({'id':x['id'],'title':x['title'],'author':x['author'],'url':'https://hy.tencent.com/research/'+x['customUrl'],'displayPublishTime':x['displayPublishTime'],'publicAt':x['publicAt'],'updatedAt':x['updatedAt'],'publishedAt':x['publishedAt'],'public_version':x['publishVersionId'],'content_path':p.relative_to(R).as_posix(),'content_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'reading':'not_yet_read'})
save('official-article-index.json',meta)
# Preserve exact article source; make an index that contains URLs only in ignored cache.
for x in meta:
 p=R/x['content_path'];s=p.read_text(encoding='utf8');urls=sorted(set(re.findall(r'https?://[^\s"<>\)]+',s)))
 (p.with_suffix('.links.json')).write_text(json.dumps(urls,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print({'articles':[{k:x[k] for k in ['id','title','url','content_path']} for x in meta]})
