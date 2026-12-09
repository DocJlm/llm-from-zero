from pathlib import Path
import json,re,hashlib
rows=[]
data=json.loads(Path('docs/.vitepress/theme/data/catalog.json').read_bytes())
for row in data:
 if row['kind']!='paper' or row['id'][6:] not in {'gpt-oss','gpt-2018','gpt-2','gpt-3','tinystories','glm','glm130b','chatglm','glm45','glmv','glm5','bebop'}:continue
 name=row['id'].removeprefix('paper-')
 notes={'gpt-oss':'gpt-oss-primary','gpt-2018':'gpt-2018-primary','gpt-2':'gpt-2-2019-primary','gpt-3':'gpt-3-primary','glm':'glm-primary-intake-v1','bebop':'glm-next-primary-v1'}
 n=notes.get(name,name+'-primary-v1')
 path=Path('research/reading',n+'.md')
 lines=path.read_text('utf8').splitlines()
 d=5 if name=='glm45' else 3
 date=re.search('2026-[0-9]{2}-[0-9]{2}',lines[d-1])[0]
 key=row['originalUrl'].split('/')[-1]
 urlLine=next(i for i,l in enumerate(lines,1) if key in l)
 if name.startswith('gpt'):
  base={'gpt-oss':'gpt-oss-v1','gpt-2018':'gpt-2018','gpt-2':'gpt-2-2019','gpt-3':'gpt-3-v4'}[name]
  file='papers/'+base+'/source.pdf'
 else:
  folders={'tinystories':'tinystories-primary-v2','glm':'glm-primary-intake-v1/glm2021-v2','bebop':'glm-next-primary-v1/bebop-v1'}
  file=folders.get(name,n+'/paper-v'+key.split('v')[-1])+'/paper.pdf'
 sha=hashlib.sha256((Path('.references')/file).read_bytes()).hexdigest()
 src=path if sha in path.read_text('utf8') else Path('research/manifests',n+'.json')
 assert sha in src.read_text('utf8')
 rows.append(dict(id=row['id'],date=date,primary=row['originalUrl'],note=path.as_posix(),date_line=d,url_line=urlLine,source=src.as_posix(),file=file,sha256=sha))
 print(name,date,urlLine,sha[:10])
assert len(rows)==12
result=dict(scope="按既有阅读笔记核主论文的版本标识、历史日期和文件摘要。未在本轮重读原论文，未将主论文核查日期推广到每条次级来源。",rows=rows)
Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
