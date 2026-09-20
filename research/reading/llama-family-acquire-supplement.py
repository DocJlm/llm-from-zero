"""Fixed small code and official web entries; acquisition is not reading."""
import importlib.util
import json
from pathlib import Path
from html.parser import HTMLParser

class ReadableText(HTMLParser):
    def __init__(self):
        super().__init__();self.skip=0;self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','noscript'):self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript'):self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip and data.strip():self.parts.append(data.strip())

spec=importlib.util.spec_from_file_location('family_acquire',Path(__file__).with_name('llama-family-acquire.py'))
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
sources=[]
targets=[
 ('meta-llama/llama','57b0eb62de0636e75af471e49e2f1862d908d9d8',['README.md','MODEL_CARD.md','llama/model.py','llama/tokenizer.py','llama/generation.py']),
 ('meta-llama/llama','7565eb6fee2175b2d4fe2cfb45067a61b35d7f5e',['README.md','llama/model.py','llama/tokenizer.py','llama/generation.py']),
 ('meta-llama/llama-models','0e0b8c519242d5833d8c11bffc1232b77ad7f301',
  ['models/llama3_2/MODEL_CARD_VISION.md','models/llama3/model.py','models/llama3/tokenizer.py',
   'models/llama3/multimodal/model.py','models/llama4/model.py','models/llama4/tokenizer.py'])]
for repo,commit,names in targets:
    for name in names:
        try:
            _,r=a.get(f'https://raw.githubusercontent.com/{repo}/{commit}/{name}',f'repos/{repo.rsplit("/",1)[1]}/{commit}/{name}',5_000_000)
            r.update(repository=repo,commit=commit,upstream_path=name);sources.append(r)
        except Exception as e:sources.append(dict(url=f'https://raw.githubusercontent.com/{repo}/{commit}/{name}',error=str(e),status='not_acquired'))
for label,url in [('llama4-release','https://ai.meta.com/blog/llama-4-multimodal-intelligence/'),
                  ('meta-current-index','https://ai.meta.com/'),
                  ('muse-spark-family-boundary','https://ai.meta.com/blog/introducing-muse-spark-msl/')]:
    try:
        blob,r=a.get(url,f'web/{label}.html',10_000_000)
        parser=ReadableText();parser.feed(blob.decode('utf-8'))
        out=a.CACHE/'web'/f'{label}.txt'
        if not out.exists():
            with out.open('x',encoding='utf-8') as f:f.write('\n'.join(parser.parts))
        r['extracted_text']=out.relative_to(a.ROOT).as_posix();sources.append(r)
    except Exception as e:sources.append(dict(url=url,error=str(e),status='not_acquired'))
out=a.ROOT/'research/reading/llama-family-acquisition-supplement.json'
with out.open('x',encoding='utf-8') as f:json.dump(sources,f,ensure_ascii=False,indent=2)
print(json.dumps([dict(path=r.get('path'),error=r.get('error')) for r in sources],ensure_ascii=False,indent=2))
