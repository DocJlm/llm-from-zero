from pathlib import Path
import ast,hashlib,json,urllib.request

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/research-methods/replication-target-v1'
assert OUT.is_dir() and not any(OUT.iterdir())
def identity(path):
    b=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
documents=[]
for name in ['numerical_accuracy','randomness']:
    url=f'https://raw.githubusercontent.com/pytorch/pytorch/v2.9.1/docs/source/notes/{name}.rst'
    with opener.open(url,timeout=30) as response:
        assert response.status==200
        data=response.read()
    data.decode('utf-8')
    path=OUT/(name+'.rst.txt')
    with path.open('xb') as f:f.write(data)
    documents.append({'url':url,'file':identity(path),'state':'acquired; selected actual reading recorded separately'})
installed=[]
for rel,name in [('torch/nn/modules/module.py','installed-module.py'),('torch/testing/_comparison.py','installed-comparison.py')]:
    original=ROOT/'.venv-dense/Lib/site-packages'/rel
    path=OUT/name
    with path.open('xb') as f:f.write(original.read_bytes())
    tree=ast.parse(path.read_text(encoding='utf-8'))
    if name=='installed-module.py':
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Module')
        ranges=[[n.lineno,n.end_lineno] for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in ['train','eval']]
    else:
        fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='assert_close')
        ranges=[[fn.lineno,fn.lineno+79]]
    installed.append({'installed_path':str(original),'file':identity(path),'read_ranges':ranges,'scope':'selected methods or leading docstring only; not entire installed file'})
upstream=ROOT/'.references/adaptation-primary/microsoft/LoRA/loralib/layers.py'
assert identity(upstream)['sha256']=='ea9fa6bd0930dfbf5af08440f6c71aeab3408cf07d3cca7620c86c45ea730797'
license_path=upstream.parents[1]/'LICENSE.md'
source={'url':'https://github.com/microsoft/LoRA/blob/c4593f060e6a368d7bb5af5273b8e42810cdef90/loralib/layers.py',
        'commit':'c4593f060e6a368d7bb5af5273b8e42810cdef90','file':identity(upstream),
        'license':identity(license_path),'line_count':len(upstream.read_text(encoding='utf-8').splitlines())}
pineau=[{'page':i,'text':identity(ROOT/f'.references/research-methods/pineau-2021/page-{i:02d}.txt'),
         'image_viewed':i==4,**({'image':identity(ROOT/f'.references/research-methods/pineau-2021/page-{i:02d}.png')} if i==4 else {})} for i in [3,4,7,10]]
manifest={'date':'2026-10-20','pytorch_selected':'2.9.1+cpu, existing environment; not historical paper environment',
          'documents':documents,'installed_selected_sources':installed,'upstream':source,'pineau_reread':pineau,
          'reading_notes':'research/reading/replication-target-primary-v1.md','upstream_execution_at_capture':False}
target=ROOT/'research/manifests/replication-target-sources-v1.json'
with target.open('x',encoding='utf-8') as f:f.write(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'documents':2,'installed_partial_files':2,'upstream_lines':source['line_count'],'pineau_text_pages':4,'pineau_images':1}))
