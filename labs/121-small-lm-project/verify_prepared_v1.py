"""Independent raw-input reconstruction for this declared preparation protocol."""
from pathlib import Path
import argparse,hashlib,json,struct,unicodedata
def digest(raw):return hashlib.sha256(raw).hexdigest()
def verify(index,prepared):
    index=Path(index).resolve();prepared=Path(prepared).resolve()
    report=json.loads((prepared/'report.json').read_bytes())
    assert report['raw_index_sha256']==digest(index.read_bytes())
    manifest=json.loads((prepared/'manifest.json').read_bytes())
    assert {p.name for p in prepared.iterdir()}=={x['path'] for x in manifest['files']}|{'manifest.json'}
    for f in manifest['files']:
        b=(prepared/f['path']).read_bytes();assert len(b)==f['bytes'] and digest(b)==f['sha256']
    original=[]
    for line in index.read_bytes().splitlines():
        row=json.loads(line);p=(index.parent/row['path']).resolve();assert p.is_relative_to(index.parent)
        raw=p.read_bytes();assert digest(raw)==row['raw_sha256']
        text=unicodedata.normalize('NFC',raw.decode('utf-8').replace('\r\n','\n').replace('\r','\n')).strip('\n')
        original.append({**row,'text':text,'normalized_sha256':digest(text.encode('utf-8'))})
    group_split={}
    for r in original:group_split.setdefault(r['source_group'],set()).add(r['split'])
    assert all(len(s)==1 for s in group_split.values())
    digests={}
    for r in original:digests.setdefault(r['normalized_sha256'],[]).append(r)
    quarantined={r['id'] for group in digests.values() if len({r['split'] for r in group})>1 for r in group}
    assert sorted(quarantined)==report['audit']['cross_split_quarantined_ids']
    canonical={min(r['id'] for r in group) for group in digests.values() if not any(r['id'] in quarantined for r in group)}
    stats={}
    for role in ['train-retain','train-dedup','validation','test']:
        split='train' if role.startswith('train-') else role
        expected=sorted((r for r in original if r['split']==split and r['id'] not in quarantined and (role=='train-retain' or r['id'] in canonical)),key=lambda x:x['id'])
        docs=[json.loads(line) for line in (prepared/(role+'.jsonl')).read_bytes().splitlines()]
        assert [r['id'] for r in docs]==[r['id'] for r in expected]
        assert [r['text'] for r in docs]==[r['text'] for r in expected]
        tokens=[v[0] for v in struct.iter_unpack('<H',(prepared/(role+'.u16')).read_bytes())]
        wanted=[v for r in expected for v in [256,*r['text'].encode('utf-8'),257]]
        assert tokens==wanted
        offsets=json.loads((prepared/(role+'-offsets.json')).read_bytes());position=0
        for row,entry in zip(expected,offsets['offsets'],strict=True):
            b=row['text'].encode('utf-8');assert entry['id']==row['id'] and entry['start']==position and entry['stop']==position+len(b)+2
            position=entry['stop']
        actual={'documents':len(expected),'normalized_bytes':sum(len(r['text'].encode('utf-8')) for r in expected),'stream_tokens':len(tokens),'document_eos_targets':len(expected)}
        assert report['statistics'][role]==actual;stats[role]=actual
    tokenizer=json.loads((prepared/'tokenizer.json').read_bytes())
    assert [tokenizer[k] for k in ['vocab_size','bos','eos','pad']]==[259,256,257,258]
    assert tokenizer['learned_from_corpus'] is False
    return {'passed':True,'scope':'independent raw normalization/grouping and exact stream reconstruction; no imported production module or model execution',
            'statistics':stats,'raw_records':len(original),'manifest_sha256':digest((prepared/'manifest.json').read_bytes()),'model_executed':False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',required=True);p.add_argument('--prepared',required=True);p.add_argument('--output',required=True);args=p.parse_args()
    output=Path(args.output);assert not output.exists();result=verify(args.index,args.prepared)
    with output.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
