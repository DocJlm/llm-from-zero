from pathlib import Path
import datetime,hashlib,json,requests
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
session=requests.Session();session.trust_env=False;session.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
rows=[]
def fetch(url,p,kind,revision,max_bytes=1000000):
 r=session.get(url,timeout=55,stream=True);r.raise_for_status();parts=[];n=0
 for b in r.iter_content(1024*1024):
  parts.append(b);n+=len(b);assert n<=max_bytes
 b=b''.join(parts);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 row=dict(path=p.relative_to(R).as_posix(),url=url,revision=revision,kind=kind,bytes=n,sha256=hashlib.sha256(b).hexdigest(),retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),state_at_acquisition='unread')
 rows.append(row)
 with (D/'supplement-acquired.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
 return b
rev='5df63a7203cdb9328d824a27b682e77c7b9928be'
for path in ['vllm/transformers_utils/processors/pixtral.py','vllm/v1/spec_decode/llm_base_proposer.py']:
 fetch(f'https://raw.githubusercontent.com/vllm-project/vllm/{rev}/{path}',S/'vllm'/path,'pinned_backend_source',rev)
meta=json.loads((R/'.references/mistral-general-adopted-v1/hf/Mistral-Medium-3.5-128B/metadata.json').read_text('utf8'));assert 'tekken.json' in {x['rfilename'] for x in meta['siblings']}
rev=meta['sha'];p=S/'hf/Mistral-Medium-3.5-128B/tekken.json'
data=json.loads(fetch(f'https://huggingface.co/mistralai/Mistral-Medium-3.5-128B/resolve/{rev}/tekken.json',p,'native_tokenizer_asset_scoped_fields_only',rev,max_bytes=100000000))
selected={'source':p.relative_to(R).as_posix(),'revision':rev,'top_level_keys':list(data),'config':data.get('config'),'image':data.get('image'),'multimodal':data.get('multimodal'),'selected_special_tokens':[x for x in data.get('special_tokens',[]) if x.get('token_str') in ['[IMG]','[IMG_BREAK]','[IMG_END]'] or x.get('rank') in [10,12,13]],'vocab_entries_not_read':len(data.get('vocab',[])),'all_vocab_read_credit':0,'tokenizer_executed':False}
(D/'native-tokenizer-selected-fields.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(selected,ensure_ascii=False))
