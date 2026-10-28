from pathlib import Path
from html.parser import HTMLParser
import json,sys
R=Path(__file__).resolve().parents[2];S=R/'.references'/Path(__file__).resolve().parent.name
print('REFRESH_VISIBLE_BYTES_EQUAL', (S/'mistral3-refresh-visible.txt').read_bytes()==(R/'.references/mistral-successors-primary-v1/mistral3-blog-visible.txt').read_bytes())
for name in sys.argv[1:]:
 x=json.loads((S/(name+'-links.json')).read_bytes())
 print('\nSOURCE',name)
 for u in x['links']:
  if 'huggingface.co' in u or '/models/' in u:print('MODEL_LINK',u)
 for i,im in enumerate(x['images']):print('IMG',i,json.dumps({k:v for k,v in im.items() if k in ['alt','src','width','height']},ensure_ascii=False))
 print('FRAMES',json.dumps(x['iframes']))
class Components(HTMLParser):
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='script':print('SCRIPT',a)
  elif tag=='astro-island' or any('chart' in str(v).lower() for k,v in attrs):
   print('COMPONENT',tag,str(a)[:1000])
if 'small31' in sys.argv:Components().feed((S/'small31.html').read_text('utf8'))
