"""Parse interface files as data and reconcile GPU navigation with prior, separately read chapters."""
from collections import Counter
import json
from pathlib import Path
import subprocess

from systems_attachment_evidence import Attachments,cache,media

IDS = [217,218,219,220,221,222,*range(223,235),237,430,431,432,2364,4207,*range(4313,4318),
       4321,4376,4535,*range(4543,4557),4577,4608,4758,4887,*range(4889,4894),*range(4899,4904),
       5015,5062,5064,5065,5067,5115,5121,*range(5124,5134),5139,5140,5141,
       5142,5143,5144,5220,5221,5224,5252,5254,5255,5256,5257,5260,5262,5595]
PREVIOUS = media.MAN/"systems-version-branches-20261214.json"
PIN = "64d2af583cd7ce397874ff70cf2ef07ddd88289fc3fe11063f53b06cb8c9c86f"


def model():
    key = 'dd83f5cb02aa2938b66bba9a9998d38d0517c1f3'
    folder = cache.cache_root()/'.references'/'lfm25-20261214'/key
    source = 'https://huggingface.co/LiquidAI/LFM2.5-8B-A1B/resolve/'+key+'/'
    prior = media.D/'systems-lfm-config-crosscheck.json'
    old = media.read(prior)
    raw = (folder/'config.json').read_bytes()
    card = (folder/'README.md').read_bytes()
    assert media.digest(card)=='aa90ea303d75b98e00a808e44ed0143a1338b2c926e4c0a5057616386eee9fa5'
    assert media.digest(raw)==old['sha256']=='9c0255c2d5c744c99b760a12edca2572935348dae340e79e2e6625af975d2d68'
    config = json.loads(raw)
    assert old['config']==config
    assert (config['num_experts'],config['num_experts_per_tok'])==(32,4)
    assert config['num_dense_layers']==2 and config['num_hidden_layers']==24
    assert '8.3B total / 1.5B active' in card.decode()
    # Batch toy: never infer the count of distinct experts from the number of token slots.
    rows = [tuple(range(4)),tuple(range(2,6)),tuple(range(4))]
    assert all(len(set(chosen))==4 and max(chosen)<32 for chosen in rows)
    counts = Counter(i for route in rows for i in route)
    assert sum(counts.values())==12 and len(counts)==6
    return dict(config=source+'config.json',card=source+'README.md',old=old['commit'],
                config_sha256=media.digest(raw),card_sha256=media.digest(card),prior=media.digest(prior.read_bytes()),
                experts=32,per_token=4,toy_assignments=rows,counts=counts,loaded_weights=False)


def check(b):
    files = []
    suffixes = Counter()
    for i in IDS:
        data = b.raw(i)
        path = media.local(b.rows[i])
        suffixes[path.suffix]+=1
        files.append(dict(path=str(path),id=i,sha256=media.digest(data)))
    assert suffixes=={'.vue':53,'.css':15,'.tsx':14,'.jsx':2,'.mjs':8,'.mts':2}
    runner = Path(__file__).with_suffix('.mjs')
    run = subprocess.run(['node',str(runner)],input=json.dumps(files).encode(),
                         capture_output=True,check=True)
    out = json.loads(run.stdout)
    assert set(map(int,out['result']))==set(IDS)
    assert out['result']['221']['appendices']==dict(slots=5,positions=[0,1,2,4],
            mapCalls=4,afterSerialization=[True,True,True,None,True])
    assert all(out['result'][str(i)]['template'] for i in IDS if b.rows[i]['path'].endswith('.vue'))
    nav = out.pop('outline')
    assert [item['n'] for item in nav]==[*range(20),None,None,None,None]
    assert sum(item.get('sections',0) for item in nav)==138
    refs = {}
    for q in nav:
        i, = [i for i,r in b.rows.items() if r['repository']==b.rows[221]['repository'] and r['path']==q['path']]
        assert b.rows[i]['reading_status']=='full_text_read'
        body = b.raw(i).decode('utf-8-sig')
        assert q['lead'].strip()
        refs[i]=dict(n=q['n'],lead_sha256=media.digest(q['lead'].encode()),sections=q.get('sections'))
        if q['n']==19:
            assert '只激活 1 个专家' in q['lead'] and '只激活 1 个专家' in body
    assert len(refs)==24
    assert 'doc-before' in b.raw(238).decode()
    return dict(parser=media.digest(runner.read_bytes()),syntax=out,suffixes=suffixes,chapters=refs,
                external=model(),executed_sites=False)


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
