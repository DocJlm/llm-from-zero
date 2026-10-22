from pathlib import Path
import difflib,json,re
from html.parser import HTMLParser
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
class Body(HTMLParser):
 def __init__(self,root):super().__init__(convert_charrefs=True);self.root=root;self.active=0;self.skipped=[];self.parts=[];self.media=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag==self.root:self.active+=1
  if not self.active:return
  if tag in ['script','style','nav','header','footer']:self.skipped.append(tag)
  if self.skipped:return
  if tag in ['div','p','li','h1','h2','h3','h4','tr','table','figure','section','br','pre']:self.parts.append('\n')
  if tag=='img':self.media.append({k:a[k] for k in ['src','alt','srcset'] if a.get(k)})
  if tag=='math' and a.get('alttext'):self.parts.append('\n[MATH] '+a['alttext']+'\n')
 def handle_endtag(self,tag):
  if self.skipped and tag==self.skipped[-1]:self.skipped.pop()
  if self.active and tag in ['div','p','li','h1','h2','h3','h4','tr','table','figure','section','pre']:self.parts.append('\n')
  if tag==self.root:self.active-=1
 def handle_data(self,data):
  if self.active and not self.skipped:self.parts.append(data)
records=[]
for name in ['abstract-v2','series-v2','m2-launch','m21-posttraining']:
 source=(C/(name+'.html')).read_text(encoding='utf8');body=Body('article' if '<article' in source else 'main' if '<main' in source else 'body');body.feed(source)
 lines=[x.strip() for x in ''.join(body.parts).splitlines() if x.strip()];(C/(name+'-body.txt')).write_text('\n'.join(lines)+'\n',encoding='utf8')
 media=body.media
 records.append({'source':name+'.html','derived':name+'-body.txt','text_lines':len(lines),'media':media,'state':'extracted_not_read'})
texts=[(C/('series-'+v)/'layout-normalized.txt').read_text(encoding='utf8').splitlines() for v in ['v1','v2']]
diff='\n'.join(difflib.unified_diff(*texts,fromfile='series-v1',tofile='series-v2',lineterm=''))+'\n';(C/'series-version-diff.txt').write_text(diff,encoding='utf8')
badpages=[p.name for p in sorted((C/'series-v2').glob('page-*.txt')) if '[UNMAPPED_' in p.read_text(encoding='utf8')]
(D/'html-extraction.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'html_sources':[{'name':r['source'],'lines':r['text_lines'],'media':len(r['media'])} for r in records],'version_diff_lines':len(diff.splitlines()),'unmapped_pages':badpages}))
