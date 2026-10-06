"""Save the official displayed Python source, without importing or executing it."""
import ast
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.request import Request, urlopen

url = 'https://pillow.readthedocs.io/en/stable/_modules/PIL/ImageOps.html'
folder = Path('.references/multimodal-image-input/imageops-source-v1')
manifest = Path('research/manifests/multimodal-imageops-source-v1.json')
assert not folder.exists() and not manifest.exists()
with urlopen(Request(url, headers={'User-Agent':'llm-from-zero-source-research/1.0'}), timeout=30) as r:
    raw = r.read(); final_url = r.url; status = r.status
assert b'12.3.0 documentation' in raw
class Code(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.active=False; self.parts=[]; self.count=0
    def handle_starttag(self, tag, attrs):
        if tag == 'pre': self.active=True; self.count+=1
    def handle_endtag(self, tag):
        if tag == 'pre': self.active=False
    def handle_data(self, text):
        if self.active and text != '[docs]': self.parts.append(text)
p=Code();p.feed(raw.decode('utf-8'));assert p.count==1
source=''.join(p.parts); tree=ast.parse(source)
folder.mkdir(parents=True)
html=folder/'ImageOps.html';html.write_bytes(raw)
code=folder/'ImageOps.py';code.write_text(source,encoding='utf-8',newline='\n')
def identity(path):
    b=path.read_bytes();return dict(path=path.as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
record=dict(acquired_utc=datetime.now(timezone.utc).isoformat(),url=url,final_url=final_url,http_status=status,
            observed_version='12.3.0',status='acquired_not_read_or_executed',html=identity(html),code=identity(code),
            extraction='single HTML pre, preserve text/code whitespace, omit Sphinx [docs] back-link labels; AST parsed but not executed',
            selected_function_locations=[dict(name=n.name,first=n.lineno,last=n.end_lineno) for n in tree.body
                if isinstance(n,ast.FunctionDef) and n.name in ['fit','contain','cover','pad','exif_transpose']])
manifest.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))
