"""Add the fixed causal-LM loss source to verify the internal shift boundary."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
manifest_path = ROOT/'research/manifests/language-generation-primary.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
commit = '753d61104116eefc8ffc977327b441ee0c8d599f'
for path in ('src/transformers/loss/loss_utils.py','src/transformers/models/gpt2/modeling_gpt2.py'):
    if any(source.get('path') == path for source in manifest['sources']): continue
    url = f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/{path}'
    destination = ROOT/'.references/language-generation-primary'/Path(path).name
    if destination.exists(): raise FileExistsError(destination)
    with urlopen(Request(url,headers={'User-Agent':'llm-from-zero source reading'}),timeout=60) as response:
        data = response.read()
    destination.write_bytes(data)
    manifest['sources'].append({'url':url,'repository':'huggingface/transformers','version':'v4.57.6',
        'commit':commit,'path':path,'cache_path':destination.relative_to(ROOT).as_posix(),
        'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'state':'acquired_not_read'})
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Added fixed causal-LM loss sources; no upstream code executed.')
