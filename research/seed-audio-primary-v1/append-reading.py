from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent;R=D.parents[1]
rows=json.loads((D/sys.argv[1]).read_bytes());path=D/'reading-progress.jsonl'
old=[json.loads(x) for x in path.read_text('utf8').splitlines()] if path.exists() else []
ids={r['id'] for r in old};docs={x['name']:x for x in json.loads((D/'pdf-index.json').read_bytes())['documents']}
if (D/'disclosure-index.json').exists():
    docs.update({x['name']:x for x in json.loads((D/'disclosure-index.json').read_bytes())['documents']})
for r in rows:
    assert r['id'] not in ids and len(r['observation'])>35;ids.add(r['id'])
    if r['source'] in docs:
        assert set(r['pages'])<=set(range(1,docs[r['source']]['pages']+1))
        assert set(r.get('original_pages_viewed',[]))<=set(r['pages'])
    else:
        p=R/'.references'/D.name/'pages'/(r['source']+'.txt')
        assert r['lines']==[1,len(p.read_text('utf8').splitlines())]
    assert r.get('video_viewed',False) is False and r.get('audio_listened',False) is False
with path.open('a',encoding='utf8',newline='\n') as f:
    for r in rows:f.write(json.dumps(r,ensure_ascii=False)+'\n')
print(json.dumps({'added':len(rows),'total':len(old)+len(rows),'batch':sys.argv[1]}))
