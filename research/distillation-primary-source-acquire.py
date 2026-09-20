"""Pin a public TRL implementation and modern engineering entry; do not execute it."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from hashlib import sha256
import base64
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/distillation-primary'
SHA='9000c02b494388d9028bfcc94f1aa7962803a104'
FILES=['trl/trainer/gkd_trainer.py','trl/trainer/gkd_config.py','docs/source/gkd_trainer.md','examples/scripts/gkd.py']

def ident(path):
    body=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(body),'sha256':sha256(body).hexdigest()}

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research/1.0'}),timeout=45) as response:
        return response.read(),response.geturl()

def acquire(item):
    name,blob=item
    url=f'https://raw.githubusercontent.com/huggingface/trl/{SHA}/{name}'
    body_json,resolved=fetch(blob['url'])
    encoded=json.loads(body_json)
    assert encoded['encoding']=='base64'
    body=base64.b64decode(encoded['content'])
    assert len(body)==encoded['size']
    path=BASE/f'trl/{SHA}/{name}';path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as handle:handle.write(body)
    return {'repository_file':name,'url':url,'retrieved_via_git_blob':resolved,'git_blob_sha':blob['sha'],**ident(path),'lines':len(body.decode('utf-8').splitlines()),'reading_status':'acquired_only_not_read'}

def main():
    tree_url=f'https://api.github.com/repos/huggingface/trl/git/trees/{SHA}?recursive=1'
    tree_body,_=fetch(tree_url);tree=json.loads(tree_body)
    assert not tree.get('truncated')
    selected={e['path']:e for e in tree['tree'] if e['path'] in FILES}
    assert set(selected)==set(FILES)
    tree_path=BASE/'trl/tree.json';tree_path.parent.mkdir(parents=True,exist_ok=True)
    with tree_path.open('xb') as handle:handle.write(tree_body)
    with ThreadPoolExecutor(max_workers=4) as pool:records=list(pool.map(acquire,[(f,selected[f]) for f in FILES]))
    blog_url='https://thinkingmachines.ai/blog/on-policy-distillation/'
    body,resolved=fetch(blog_url)
    path=BASE/'engineering/thinkingmachines-on-policy-distillation.html';path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as handle:handle.write(body)
    payload={'acquired_utc':datetime.now(timezone.utc).isoformat(),'repository':'huggingface/trl','tag':'v0.24.0','commit':SHA,
             'tag_verification':'git ls-remote returned refs/tags/v0.24.0 at this commit; selected historical public implementation, not latest API or original closed training code',
             'acquisition_note':'Raw fixed-commit URLs returned HTTP404 before any files; git tree and git blob API used instead. No upstream code executed.',
             'git_tree':ident(tree_path),'files':records,'engineering_entries':[{'url':blog_url,'resolved':resolved,'title':'On-Policy Distillation','author':'Kevin Lu, Thinking Machines Lab','date':'2025-10-27',
                                                    'snapshot':ident(path),'reading_status':'entry_metadata_confirmed_only_full_text_pending'}]}
    out=ROOT/'research/manifests/distillation-primary-source-acquisition.json'
    with out.open('x',encoding='utf-8') as handle:json.dump(payload,handle,ensure_ascii=False,indent=2);handle.write('\n')
    print(json.dumps(payload,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
