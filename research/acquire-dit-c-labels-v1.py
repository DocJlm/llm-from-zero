"""Verify the eight author-demo class IDs against the Keras primary class-index resource."""
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler
from datetime import datetime,timezone
import ast,hashlib,json,yaml

ROOT=Path(__file__).resolve().parents[1];CACHE=ROOT/'.references/multimodal-dit/c-labels-v1'
OUT=ROOT/'research/manifests/multimodal-dit-c-labels-v1.json'
assert not CACHE.exists() and not OUT.exists();CACHE.mkdir(parents=True)
op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));files=[]
def get(url,name):
    with op.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=30) as r:
        body=r.read(500001);assert len(body)<=500000
    p=CACHE/name;p.write_bytes(body);files.append({'path':p.relative_to(ROOT).as_posix(),'url':url,'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()});return body
ref=json.loads(get('https://api.github.com/repos/keras-team/keras/git/ref/heads/master','keras-ref.json'))
sha=ref['object']['sha']
source=get(f'https://raw.githubusercontent.com/keras-team/keras/{sha}/keras/src/applications/imagenet_utils.py','imagenet_utils.py')
body=get('https://storage.googleapis.com/download.tensorflow.org/data/imagenet_class_index.json','imagenet_class_index.json')
assert hashlib.md5(body).hexdigest()=='c2c37ea517e94d9795004a39431a14cb'
assert b'c2c37ea517e94d9795004a39431a14cb' in source
mapping=json.loads(body);assert set(mapping)=={str(i) for i in range(1000)}
base=ROOT/'.references/multimodal-latent-image/c-inputs-v1/ldm/data'
old=yaml.safe_load((base/'index_synset.yaml').read_text('utf-8'))
names=ast.literal_eval('{'+(base/'imagenet_clsidx_to_label.txt').read_text('utf-8')+'}')
selected=[]
for cid in [207,360,387,974,88,979,417,279]:
    selected.append({'class_id':cid,'adopted_synset':mapping[str(cid)][0],'adopted_label':mapping[str(cid)][1],
                     'LDM_index_synset':old[cid],'LDM_label_text':names[cid],
                     'synset_matches':old[cid]==mapping[str(cid)][0]})
report={'created_at':datetime.now(timezone.utc).isoformat(),'keras_commit':sha,'files':files,
        'publisher_MD5_verified':True,'full_mapping_machine_parsed':True,'manually_inspected_ids':[r['class_id'] for r in selected],
        'selected':selected,'remaining_992_human_read':False,'image_data_downloaded':False,
        'scope':'selected eight label verification only; cached upstream LDM table not modified'}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'keras_commit':sha,'selected':selected},ensure_ascii=False))
