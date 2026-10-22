from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;p=R/'.references/minimax01-vision-v1/tokenizer/tokenizer.json';assert not p.exists()
rev='308b79934be140a43a0fb80f82b4e20d0ebe3cb8';url=f'https://huggingface.co/MiniMaxAI/MiniMax-VL-01/resolve/{rev}/tokenizer.json'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
with opener.open(url,timeout=60) as response:data=response.read();status=response.status
p.write_bytes(data);m=json.loads((D/'tokenizer-acquisition.json').read_bytes());m['sources'].append({'url':url,'path':p.relative_to(R).as_posix(),'bytes':len(data),'status':status,'sha256':hashlib.sha256(data).hexdigest(),'read_state':'runtime_payload_and_selected_added_token_entries_only_not_full_text_read'})
(D/'tokenizer-acquisition.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
t=json.loads(data);print(json.dumps({'bytes':len(data),'added_tokens':t['added_tokens']},ensure_ascii=False))
