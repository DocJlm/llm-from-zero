"""Check the pinned course data and the saved split, never run upstream notebook code."""
import ast
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import tokenizers
from tokenizers import Tokenizer
from cookbook_media import CACHE, D, ROOT, REPO, COMMIT, TABLE, blob, locate, progress, read, rows, sha, source

NAME='cookbook-finetuning-20261213'
FOLDER='content/选修-Finetuning Large Language Models/'
EXTRA=ROOT/'.references/cookbook-media-20261213'
HF='05bd680b81d69a7a1d38193873f1487d73e535bf'
PYTHIA='de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852'
TOKENIZER=ROOT/'.references/starter-pythia-replay/hub/models--EleutherAI--pythia-70m/snapshots'/PYTHIA/'tokenizer.json'
NOTES=['cookbook-semantic-20261213.jsonl','cookbook-retrieval-20261213.jsonl',NAME+'.jsonl']


def digest(b):
    return sha256(b).hexdigest()


def check_inputs():
    folder=[r for r in rows(D/'systems-corpus-coverage-audit.jsonl')
            if r['repository']==REPO and r['path'].startswith(FOLDER)]
    evidence=[]
    books={}
    for r in folder:
        path=r['path']
        p=CACHE/path
        assert r['commit']==COMMIT and p.stat().st_size==r['bytes'] and blob(p)==r['blob_sha']
        if r['ledger']:
            item=rows(D/r['ledger'])[r['ledger_line']-1]
            assert path==item['path'] and r['sha256']==sha(p) and r['read_scope']==item['read_scope']
        else:
            assert p.name=='lamini_docs.jsonl'
        evidence.append(dict(path=path,sha256=sha(p),ledger=r['ledger'],line=r['ledger_line']))
        if path.endswith('.ipynb'):
            books[int(p.name[0])]=read(p)['cells']
    docs=[r for r in folder if r['path'].endswith(('.md','.ipynb','.py'))]
    media=rows(TABLE)
    pics=[]
    notes=rows(D/NOTES[-1])
    for n in notes:
        i=n['row']
        r=media[i-1]
        p=CACHE/n['path']
        assert r['path']==n['path'] and blob(p)==r['blob_sha'] and r['commit']==COMMIT
        hits=locate(docs,r['path'])
        assert len(hits)==1 and hits[0]['path']==r['source_references'][0]['path'],i
        pics.append(dict(row=i,sha256=sha(p),at=hits[0]))
    assert len(pics)==len(set(p['row'] for p in pics))==24 and len(folder)==19
    attached=[]
    for j,cells in books.items():
        for k,c in enumerate(cells):
            for label,payload in c.get('attachments',{}).items():
                assert 'attachment:'+label in source(c) and list(payload)==['image/png']
                raw=base64.b64decode(''.join(payload['image/png']))
                attached.append(dict(chapter=j,cell=k,bytes=len(raw),sha256=digest(raw)))
    assert [(x['chapter'],x['cell']) for x in attached]==[(6,33),(6,52),(6,53)]
    assert 'seed=123' in source(books[5][63]) and 'test_size=0.1' in source(books[5][63])
    assert 'use_hf = True' in source(books[6][10]) and 'lamini/lamini_docs' in source(books[7][5])
    return books,dict(files=evidence,pictures=pics,attachments=attached,
                      notes_sha256=sha(D/NOTES[-1]),cells={k:len(v) for k,v in books.items()})


def load_data():
    path=CACHE/FOLDER/'lamini_docs.jsonl'
    data=rows(path)
    assert len(data)==1400 and all(set(r)=={'question','answer'} for r in data)
    assert all(type(v) is str for row in data for v in row.values())
    meta=read(EXTRA/'lamini-hub.json')
    tree=read(EXTRA/'lamini-tree.json')
    assert meta['sha']==HF
    assert blob(EXTRA/'datasets.py')=='7c4729f6e77e3a15423aff1423069970f814b777'
    url='https://huggingface.co/datasets/lamini/lamini_docs/resolve/'+HF+'/'
    assert sha(TOKENIZER)=='c24618a1b3e6a38167beff1c72cffd126c3a66254347304b50547d12c5f25624'
    input_files=dict(jsonl=sha(path),datasets=sha(EXTRA/'datasets.py'),hf_revision=HF,
        datasets_url='https://github.com/huggingface/datasets/blob/2.14.3/src/datasets/arrow_dataset.py#L4419-L4522',
        tokenizer_url='https://huggingface.co/EleutherAI/pythia-70m/resolve/'+PYTHIA+'/tokenizer.json',
        tokenizer=sha(TOKENIZER),hf_card_license=meta.get('cardData',{}).get('license'))
    order=np.random.default_rng(123).permutation(len(data)).tolist()
    groups={'test':order[:140],'train':order[140:]}
    combined=[None]*len(data)
    for split,indices in groups.items():
        entry,=[s for s in tree if Path(s['path']).name.startswith(split+'-')]
        local=EXTRA/Path(entry['path']).name
        assert sha(local)==entry['lfs']['oid'] and local.stat().st_size==entry['size']
        saved=pq.read_table(local).to_pylist()
        for i,row in zip(indices,saved,strict=True):
            assert (row['question'],row['answer'])==(data[i]['question'],data[i]['answer'])
            assert combined[i] is None
            combined[i]=row
        input_files[split]=dict(url=url+entry['path'],bytes=entry['size'],sha256=sha(local),rows=len(saved),
                                one_based_order=digest(json.dumps([i+1 for i in indices]).encode()))
    return combined,groups,input_files


def normalize(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())


def audit(data,groups,clean):
    chosen={k:[i for i in g if not clean or (data[i]['question'].strip() and data[i]['answer'].strip())]
            for k,g in groups.items()}
    result={'sizes':{k:len(g) for k,g in chosen.items()}}
    for label,fn in [('raw',lambda s:s),('normalized',normalize)]:
        questions=[fn(d['question']) for d in data]
        answers=[fn(d['answer']) for d in data]
        results={}
        for name,values in [('question',questions),('answer',answers),('pair',list(zip(questions,answers)))]:
            train,test=({values[i] for i in chosen[k]} for k in ('train','test'))
            same=train & test
            results[name]=dict(unique=len(train|test),overlap=len(same),
                train_rows=[i+1 for i in chosen['train'] if values[i] in same],
                test_rows=[i+1 for i in chosen['test'] if values[i] in same])
        result[label]=results
    return result


def tokens(data,groups):
    t=Tokenizer.from_file(str(TOKENIZER))
    t.no_padding()
    t.no_truncation()
    questions=[r['question'] for r in data]
    answers=[r['answer'] for r in data]
    rendered=t.encode_batch([q+a for q,a in zip(questions,answers)])
    template=t.encode_batch(['### Question:\n'+q+'\n\n### Answer:'+a for q,a in zip(questions,answers)])
    mismatches=[]
    for i,row in enumerate(data):
        q,a=questions[i],answers[i]
        e=rendered[i]
        assert row['labels']==row['input_ids']==e.ids and row['attention_mask']==[1]*len(e.ids)
        assert template[i].ids!=e.ids
        assert t.decode(e.ids,skip_special_tokens=False)==q+a
        if t.encode(q).ids+t.encode(a).ids!=e.ids:
            offsets=[j for j,(start,end) in enumerate(e.offsets) if start<len(q)<end]
            # Check the byte boundary even when a leading space disappears from reported offsets.
            raw=(q+a).encode()
            pos=len(q.encode())
            cumulative=0
            crossed=[]
            for j,num in enumerate(e.ids):
                b=t.decode([num],skip_special_tokens=False).encode()
                assert raw[cumulative:cumulative+len(b)]==b
                if cumulative<pos<cumulative+len(b):crossed.append(j)
                cumulative+=len(b)
            assert cumulative==len(raw) and len(crossed)==1
            mismatches.append(dict(row=i+1,ids_position_zero_based=crossed[0],id=e.ids[crossed[0]],
                                   detected_by_offsets=bool(offsets)))
    assert [v['row'] for v in mismatches]==[1330,1331,1386,1394]
    checks={}
    for split,group in groups.items():
        lengths=[len(data[i]['input_ids']) for i in group]
        checks[split]=dict(matched=len(group),min=min(lengths),max=max(lengths),
            tokens=sum(lengths),shifted=sum(max(v-1,0) for v in lengths))
    examples=[]
    for q,a in [('Complete: read','ing'),('Complete: read\n','ing'),('Color? ','red'),('Color?',' red'),
                ('Color?\n','red'),('Color?','red'),('Spell: re','do')]:
        e=t.encode(q+a)
        prefix=t.encode(q).ids
        examples.append(dict(prefix=q,answer=a,before=prefix,answer_ids=t.encode(a).ids,
            together=e.ids,decoded=[t.decode([x]) for x in e.ids],offsets=e.offsets,
            after_naive_mask=e.ids[len(prefix):],prefix_stable=e.ids[:len(prefix)]==prefix))
    return dict(checked=checks,disagreements=mismatches,examples=examples,
                slide_test=t.encode('Fine Tuning is fun for all!').ids)


def saved(books,data,groups):
    def text(i):
        return ''.join(''.join(o.get('text',[])) for o in books[7][i]['outputs'])
    stream=text(22)
    records=re.findall(r'评估第(\d+)个样本: (\{[^\n]+\})',stream)
    assert len(records)==12 and [int(i) for i,s in records]==list(range(1,13))
    test=[data[i] for i in groups['test']]
    assert all(ast.literal_eval(s)==test[int(i)-1] for i,s in records)
    assert 'is_exact_match(generated_answer, answer)' in source(books[7][22])
    assert 'i > n' in source(books[7][22]) and '完全匹配个数:  0' in stream
    pairs=re.findall(r'Q(\d): predicted answer: (.*?)\nQ\1: target answer: (.*?)(?:\n\n(?=Q\d+: predicted)|\n\n$)',text(24),re.S)
    assert len(pairs)==5 and all(a==test[int(i)-1]['answer'] for i,p,a in pairs)
    assert 'a.strip() == b.strip()' in source(books[7][10])
    matches=sum(a.strip()==p.strip() for i,p,a in pairs)
    assert matches==0
    return dict(counts={i:books[7][i].get('execution_count') for i in (15,19,22,24)},
                inputs_matched=len(records),pairs_printed=len(pairs),matches_after_strip=matches,
                same_run_verified=False)


def main():
    assert __debug__
    books,inventory=check_inputs()
    data,groups,inputs=load_data()
    allrows=audit(data,groups,False)
    clean=audit(data,groups,True)
    assert allrows['raw']['pair']['unique']==1400 and allrows['raw']['question']['unique']==1397
    assert set(allrows['raw']['question']['test_rows'])=={1385,1392}
    assert clean['sizes']=={'test':139,'train':1255}
    assert clean['raw']['question']['test_rows']==[1392] and clean['raw']['question']['train_rows']==[1374]
    assert allrows['normalized']['pair']['test_rows']==[1385] and not clean['normalized']['pair']['overlap']
    marks=[[673,873,698,449],[711,864,682,594],[682,859,648,558]]
    result=dict(source=REPO,revision=COMMIT,inventory=inventory,external=inputs,script=sha(Path(__file__)),
        runtime=dict(python=sys.version.split()[0],numpy=np.__version__,pyarrow=pa.__version__,
                     tokenizers=tokenizers.__version__,unicode=unicodedata.unidata_version),
        full=allrows,nonblank=clean,examples=saved(books,data,groups),tokenization=tokens(data,groups),
        printed_means=[67.3,71.4,68.7],means_from_display=[sum(row)/40 for row in marks],
        progress=progress(NOTES),model_forward=False,ran_notebook=False)
    (D.parent/'manifests'/(NAME+'.json')).write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',
        encoding='utf8',newline='\n')
    print(result['runtime'],result['tokenization']['checked'],result['examples'],result['progress'])


if __name__=='__main__':
    main()
