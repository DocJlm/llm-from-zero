"""Compare ordinary token IDs and byte contents at the three frozen releases, without model code."""
from base64 import b64decode
from importlib import import_module
from pathlib import Path
import json

s=import_module('qwen4-shards-20261227')
HERE=Path(__file__).resolve()


def artifact(key,files,name):
    repo,rev=s.VERSIONS[key]
    entry=files[name]
    assert 0<entry['size']<=15000000
    data=s.read(f'{repo}/resolve/{rev}/{name}',entry['size'])
    assert len(data)==entry['size']
    if 'lfs' in entry:
        assert s.sha(data)==entry['lfs']['sha256']
    else:
        assert s.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==entry['blobId']
    return data


def table(data):
    words={}
    for row in data.splitlines():
        label,idx=row.split()
        idx=int(idx)
        assert idx not in words
        words[idx]=b64decode(label,validate=True)
    assert len(set(words.values()))==len(words)==248044 and set(words)==set(range(len(words)))
    return words


def compare(data,words):
    mapping=data['model']['vocab']
    reverse={i:piece for piece,i in mapping.items()}
    assert len(reverse)==len(mapping) and set(reverse)==set(words)
    # Use the 256 single-byte entries to align the alphabets. Test longer strings independently.
    codes={reverse[i]:words[i] for i in range(256)}
    assert len(codes)==256 and all(len(c)==1 for c in codes)
    assert set(codes.values())=={bytes([i]) for i in range(256)}
    differences=[]
    for i in range(256,len(reverse)):
        if b''.join(codes[c] for c in reverse[i])!=words[i]:
            differences.append(i)
    return differences


def run():
    manifests={k:s.metadata(k)[0] for k in ('v35','v4','fp8')}
    compat='tokenizer-compat/tokenizer.json'
    assert manifests['v4'][compat]==manifests['fp8'][compat]
    snapshots={}
    files={}
    for key,name in [('v35','tokenizer.json'),('v4',compat)]:
        raw=artifact(key,manifests[key],name)
        files[key]=dict(name=name,bytes=len(raw),sha256=s.sha(raw))
        snapshots[key]=json.loads(raw,object_pairs_hook=s.unique)
    vocab=artifact('v4',manifests['v4'],'tiktoken.model')
    words=table(vocab)
    old,new=snapshots.values()
    diffs={key:compare(doc,words) for key,doc in snapshots.items()}
    same=[k for k in old if old[k]==new.get(k)]
    assert old.keys()==new.keys()
    assert not any(diffs.values()),[(k,len(v),v[:3]) for k,v in diffs.items()]
    assert old['model']['merges']==new['model']['merges']
    assert len(new['model']['merges'])==247587
    assert old['normalizer']=={'type':'NFC'} and new['normalizer'] is None
    assert old['model']['ignore_merges'] is False
    assert dict(old['model'],ignore_merges=True)==new['model']
    before,after=[{row['id']:row for row in doc['added_tokens']} for doc in (old,new)]
    assert len(before)==26 and len(after)==33
    assert all(not words.keys()&x.keys() for x in (before,after))
    assert before[248068]['content']==after[248068]['content']=='<think>'
    edited=[248058,248059,248066,248067,248068,248069]
    assert sorted(after.keys()-before.keys())==list(range(248070,248077))
    for k,v in before.items():
        assert after[k]==(dict(v,special=True) if k in edited else v)
        if k in edited:
            assert v['special'] is False
    assert all(after[i]['special'] for i in after.keys()-before.keys())
    # A swapped pair preserves the number of entries, alphabet, and set of token strings.
    a,b=words[361],words[26003]
    bad=dict(words)
    bad[361],bad[26003]=b,a
    assert compare(new,bad)==[361,26003]
    return dict(program=s.sha(HERE.read_bytes()),inputs=files,rankFile=s.sha(vocab),count=len(words),
        alphabet=256,compared=len(words)-256,differences=diffs,merges=len(new['model']['merges']),
        same=same,changed=sorted(new.keys()-set(same)),addedCounts=[len(before),len(after)],
        extraIDs=sorted(after.keys()-before.keys()),retiredIDs=sorted(before.keys()-after.keys()),
        editedIDs=sorted(i for i in after.keys()&before.keys() if before[i]!=after[i]),
        injectedSwap=[361,26003],modelRuns=0)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    data=run()
    print(data['same'],data['changed'],data['extraIDs'],data['retiredIDs'],data['editedIDs'])
    target=HERE.with_suffix('.json')
    if target.exists():
        assert json.loads(target.read_bytes())==data
    else:
        with target.open('x',encoding='utf8',newline='\n') as out:
            json.dump(data,out,ensure_ascii=False,indent=2)
            out.write('\n')
