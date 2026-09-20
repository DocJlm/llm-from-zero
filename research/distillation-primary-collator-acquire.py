"""Acquire the exact collator source dependency, record bounded read units."""
import ast
import base64
from hashlib import sha256
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/distillation-primary/trl'
SHA='9000c02b494388d9028bfcc94f1aa7962803a104'

def main():
    tree=json.loads((BASE/'tree.json').read_text(encoding='utf-8'))
    item=next(e for e in tree['tree'] if e['path']=='trl/trainer/utils.py')
    encoded=json.load(urllib.request.urlopen(item['url'],timeout=45))
    body=base64.b64decode(encoded['content']);text=body.decode('utf-8');lines=text.splitlines()
    path=BASE/SHA/item['path']
    with path.open('xb') as handle:handle.write(body)
    unit=next(n for n in ast.parse(text).body if isinstance(n,ast.ClassDef) and n.name=='DataCollatorForChatML')
    snippet=BASE/SHA/'DataCollatorForChatML.txt'
    with snippet.open('x',encoding='utf-8') as handle:handle.write('\n'.join(f'{n}: {lines[n-1]}' for n in range(unit.lineno,unit.end_lineno+1))+'\n')
    payload={'source_path':path.relative_to(ROOT).as_posix(),'git_blob_sha':item['sha'],'sha256':sha256(body).hexdigest(),'total_lines':len(lines),
             'selected_unit':{'name':unit.name,'start':unit.lineno,'end':unit.end_lineno,'text':snippet.relative_to(ROOT).as_posix()},
             'status':'acquired_only_class_read_pending','scope':'Only complete DataCollatorForChatML unit is selected for reading; other utils and parent SFTTrainer remain outside scope.'}
    out=ROOT/'research/manifests/distillation-primary-collator-acquisition.json'
    with out.open('x',encoding='utf-8') as handle:json.dump(payload,handle,ensure_ascii=False,indent=2);handle.write('\n')
    print(json.dumps(payload,ensure_ascii=False))

if __name__=='__main__':main()
