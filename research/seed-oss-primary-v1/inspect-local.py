from pathlib import Path
import importlib.metadata,json
R=Path(__file__).resolve().parents[2]
identity=json.loads((R/'.references/seed-intake-v1/metadata/seed-oss-identity.json').read_text(encoding='utf8'))
tree=json.loads((R/'.references/seed-intake-v1/metadata/seed-oss-tree.json').read_text(encoding='utf8'))
print(json.dumps({'identity':identity,'files':[{'path':x['path'],'size':x.get('size'),'sha':x.get('sha')} for x in tree['tree'] if x['type']=='blob']},ensure_ascii=False))
versions={}
for name in ['torch','transformers','tokenizers','jinja2','numpy','huggingface-hub']:
    try:versions[name]=importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:versions[name]=None
print(json.dumps({'installed':versions}))
