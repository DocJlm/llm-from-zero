"""Fixed primary evidence for the observed stride/nearest boundary; no source execution."""
import ast
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import inspect
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen
from PIL import Image
import PIL._imaging as core

ROOT=Path('.references/multimodal-image-input/boundary-v1')
MANIFEST=Path('research/manifests/multimodal-image-input-boundary-v1.json')
assert not MANIFEST.exists()
recovering = ROOT.exists(); ROOT.mkdir(parents=True,exist_ok=True)
def save_once(path, raw):
    if path.exists(): assert path.read_bytes()==raw, 'Previously acquired bytes changed: '+str(path)
    else: path.write_bytes(raw)
def get(url):
    with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-source-research/1.0'}),timeout=30) as r:
        return r.read(),r.url,r.status
def identity(p):
    b=p.read_bytes();return dict(path=p.as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
raw,url,status=get('https://api.github.com/repos/python-pillow/Pillow/git/ref/tags/12.3.0')
save_once(ROOT/'tag.json',raw);ref=json.loads(raw)['object'];tag_objects=[]
while ref['type']=='tag':
    raw,url,status=get(ref['url']);p=ROOT/('tag-object-'+ref['sha']+'.json');save_once(p,raw);tag_objects.append(identity(p));ref=json.loads(raw)['object']
assert ref['type']=='commit';commit=ref['sha'];rows=[]
for name,relative in [('Geometry.c','src/libImaging/Geometry.c'),('_imaging.c','src/_imaging.c'),('Image.py','src/PIL/Image.py')]:
    raw,url,status=get(f'https://raw.githubusercontent.com/python-pillow/Pillow/{commit}/{relative}')
    p=ROOT/name;save_once(p,raw);rows.append(dict(url=url,http_status=status,identity=identity(p),reading_status='not_read'))
local=Path(Image.__file__);copy=ROOT/'installed-Image.py';save_once(copy,local.read_bytes())
assert copy.read_bytes().replace(b'\r\n',b'\n')==(ROOT/'Image.py').read_bytes()
resize,first=inspect.getsourcelines(Image.Image.resize)
raw,url,status=get('https://numpy.org/doc/2.3/reference/generated/numpy.ndarray.flags.html')
html=ROOT/'numpy-flags.html';save_once(html,raw)
# Reuse only our own previously checked parser class, not the acquisition main.
tree=ast.parse(Path('research/acquire-image-input-array-sources.py').read_bytes())
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Article')
ns={'HTMLParser':HTMLParser};exec(compile(ast.Module(body=[cls],type_ignores=[]),'<owned article parser>','exec'),ns)
parser=ns['Article']();parser.feed(raw.decode('utf-8'));assert parser.count==1 and parser.depth==0
text='\n'.join(s.rstrip() for s in ''.join(parser.parts).splitlines());text=re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+','\n\n',text).strip()+'\n'
p=ROOT/'numpy-flags.txt';save_once(p,text.encode('utf-8'))
record=dict(date=datetime.now(timezone.utc).isoformat(),status='acquired_not_read',pillow_tag='12.3.0',pillow_commit=commit,
            tag=identity(ROOT/'tag.json'),tag_objects=tag_objects,sources=rows,
            installed_python_source=identity(copy),installed_raw_bytes_match_tag=copy.read_bytes()==(ROOT/'Image.py').read_bytes(),
            installed_source_matches_tag_after_CRLF_to_LF=True,
            acquisition_recovery=dict(resumed=recovering,initial_error='exact-byte assertion failed on installed CRLF versus upstream LF; bytes retained; sources revalidated without overwriting' if recovering else None),
            installed_core=dict(filename=Path(core.__file__).name,bytes=Path(core.__file__).stat().st_size,sha256=hashlib.sha256(Path(core.__file__).read_bytes()).hexdigest()),
            installed_resize_range=[first,first+len(resize)-1],numpy_flags=dict(url=url,html=identity(html),extracted={**identity(p),'lines':len(text.splitlines())}))
MANIFEST.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'commit':commit,'sources':[(x['identity']['path'],x['identity']['bytes']) for x in rows],
                  'resize_lines':record['installed_resize_range'],'flags_lines':len(text.splitlines()),'installed_Image_matches_tag_after_line_ending_normalization':True}))
