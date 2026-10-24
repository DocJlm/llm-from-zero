from acquire import *
primary=json.loads((D/'acquisition-primary.json').read_bytes());head=primary['revision'];tree=json.loads((C/'git/tree.json').read_bytes());targets=[]
for row in tree['tree']:
 name=row['path']
 if row['type']=='blob' and (name.startswith('finetune/') or name in ['assets/benchmark.jpg','assets/benchmark-appendix.jpg']):targets.append(('git/'+name,'https://raw.githubusercontent.com/'+primary['repo']+'/'+head+'/'+name))
save('acquisition-details.json',batch(targets))
# Keep the original readable derivative. This stricter URL boundary preserves
# the rich-text link object's quote/comma keys, which v1 absorbed into URL34.
source=(C/'official/hy4-content.md').read_text(encoding='utf8');urls=[]
def repl(m):
 u=m[0]
 if u not in urls:urls.append(u)
 return '[URL-'+str(urls.index(u)+1)+']'
readable=re.sub(r'''https?://[^\s"'<>\)\}\]]+''',repl,source);(C/'official/hy4-content.readable-v2.txt').write_text(readable,encoding='utf8',newline='\n');(C/'official/hy4-content.links-v2.json').write_text(json.dumps(urls,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
save('readable-derivative-repair.json',{'source_unchanged':True,'v1_retained':True,'change':'End URL at quote and closing rich-text delimiters; old URL34 had consumed content/url syntax, no extra model claim hidden','v2_characters':len(readable),'v2_url_count':len(urls),'body_read_ranges_in_v1':[[0,7000],[7000,14000],[14000,21000],[21000,28776]],'v2_differences_still_to_read':True})
targets=[]
for i,u in enumerate(urls,1):
 path=urllib.parse.urlsplit(u).path
 if i in [8,36]:targets.append((f'official/images/{i:02d}'+Path(path).suffix,u))
rows=batch(targets)
for row in rows:
 for key in ['url','final_url']:
  if key in row:
   parts=urllib.parse.urlsplit(row[key]);row[key]=urllib.parse.urlunsplit((parts.scheme,parts.netloc,parts.path,'',''))
 row.update(public_signed_query_omitted=True,source_article='https://hy.tencent.com/research/hy4-preview')
save('acquisition-images.json',rows)
print({'git_files':len(targets),'official_images':len(rows)})
