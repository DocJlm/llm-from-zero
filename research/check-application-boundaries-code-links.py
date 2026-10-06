"""Check each generated code entry against local source type and final built HTML."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib
import json
from urllib.parse import quote

def identity(p):
    b=p.read_bytes()
    return {'path':p.as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}

class CodeLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.href=None; self.text=[]; self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            self.href=dict(attrs).get('href');self.text=[]
    def handle_data(self,data):
        if self.href is not None:self.text.append(data)
    def handle_endtag(self,tag):
        if tag=='a':
            if ''.join(self.text).strip()=='打开配套实验源码':self.links.append(self.href)
            self.href=None;self.text=[]

catalog=Path('docs/.vitepress/theme/data/catalog.json')
pages=json.loads(catalog.read_bytes())
rows=[]
for page in pages:
    html=Path('docs/.vitepress/dist/zh-cn')/(page['slug']+'.html')
    parser=CodeLinks();parser.feed(html.read_text(encoding='utf-8'))
    code=page.get('code')
    expected=[]
    if code is not None:
        path=Path(code);assert path.exists()
        assert path.resolve().is_relative_to(Path('labs').resolve())
        kind='tree' if path.is_dir() else 'blob'
        url='https://github.com/DocJlm/llm-from-zero/'+kind+'/main/'+quote(code,safe='/')
        assert page['codeLink']==url
        expected=[url]
    else:
        assert 'codeLink' not in page
    assert parser.links==expected,(page['id'],parser.links,expected)
    rows.append({'id':page['id'],'code':code,'links':parser.links,'html':identity(html)})
assert len(rows)==231 and sum(bool(r['links']) for r in rows)==86
impl=Path('labs/95-trust-boundaries/IMPLEMENTATION.md')
back='../../docs/zh-cn/course/15-applications/untrusted-data-and-permissions.md'
assert ']('+back+')' in impl.read_text(encoding='utf-8') and (impl.parent/back).is_file()
report={'status':'passed','catalog':identity(catalog),'rendered_pages_checked':len(rows),
        'code_links':86,'file_links':85,'directory_links':1,
        'pages_without_code_links':145,'lab95_backlink_resolves':True,
        'implementation':identity(impl),'rows':rows,
        'scope':'Local source existence/type, generated href and rendered anchor for every catalog page; no remote access or all-page browser visual review.'}
out=Path('research/application-boundaries-code-links.json')
with out.open('xb') as f:f.write((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({k:v for k,v in report.items() if k!='rows'},ensure_ascii=False))
