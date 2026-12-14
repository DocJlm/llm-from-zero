"""Recover counts, not rankings, from two recall tables. Relate separate scoring artefacts."""
import ast
import csv
from io import StringIO
import json
from types import SimpleNamespace

from systems_attachment_evidence import Attachments,cache

IDS = [2678,2679,5524,*range(5527,5533)]
PINS = ['d22ead2a6d4ee924b775072615980dcc9c9029d0c92a74dc10196af56333ca36',
        '2033de891b6a9a58fe9b23566eb1c0b27a97b99243529e180ee5d1ee7427dd1e']


def sheet(b,n):
    matrix = list(csv.reader(StringIO(b.raw(n).decode('utf-8-sig'))))
    keys = matrix[0]
    assert len(set(keys))==len(keys) and all(len(r)==len(keys) for r in matrix)
    return [dict(zip(keys,r)) for r in matrix[1:]]


def retrieval(b):
    src = b.raw(2695).decode('utf-8-sig')
    assert 'data = json.load(f)' in src and 'return cls(data)' in src
    qa = json.loads(b.raw(2696))
    kept = [q for q in qa if len(q['query'])>10]
    assert len(qa)==119 and len(kept)==len({r['query'] for r in kept})==110
    target = {r['query']:r['page_num'] for r in kept}
    assert all(type(n) is int for n in target.values())
    nbs = [json.loads(b.raw(i)) for i in (2697,2698)]
    assert [b.used[i]['sha256'] for i in (2697,2698)]==PINS
    text = [[''.join(c['source']) for c in nb['cells']] for nb in nbs]
    assert text[0][5]==text[1][6]
    for sample in text:
        assert all(s in '\n'.join(sample) for s in
                   ['BAAI/bge-small-zh-v1.5','data_pages = pdf_pages[13:-13]',
                    "chunk_overlap=50, separators=['。', '，', '']","QaPairs.from_json('train_dataset.json')"])
    assert 'chunk_size=200' in text[0][7] and '[200, 300, 400, 500]' in text[1][8]
    assert 'collection_name' not in ''.join(text[0]+text[1])
    edited = [SimpleNamespace(page_content=s) for s in ['甲。','乙？','丙！']]
    forline, = [s for s in text[0][8].splitlines() if s.startswith('for page in data_pages:')]
    scope = dict(data_pages=edited)
    exec(forline,scope)
    assert [p.page_content for p in edited]==['甲。','乙？','丙！'] and scope['page']=='丙!'
    exec(forline.replace(': page =',': page.page_content ='),scope)
    assert [p.page_content for p in edited]==['甲.','乙?','丙!']

    # Synthetic search returns the target PAGE on the third result, always with empty text.
    class Positions:
        def __init__(self):
            self.calls = []
        def similarity_search(self,query,k):
            self.calls.append((query,k))
            return [SimpleNamespace(metadata={'page':target[query]+int(i!=3)},page_content='')
                    for i in range(1,k+1)]

    fake = Positions()
    env = dict(Chroma=Positions,tqdm=lambda x:x,qa_pairs=SimpleNamespace(qa_pairs=qa))
    exec(text[0][5].split('\n',1)[1],env)
    test = [env['calculat_recall'](k,fake) for k in (1,3,5,10)]
    assert test==[0.,1.,1.,1.] and len(fake.calls)==440
    assert {q for q,k in fake.calls}==set(target)
    counts = {}
    for table in [2678,2679]:
        for r in sheet(b,table):
            values = [float(r['top_'+str(k)]) for k in [1,3,5,10]]
            totals = [round(v*len(kept)) for v in values]
            assert values==sorted(values) and all(0<=v<=1 and v==n/110 for v,n in zip(values,totals))
            counts[r['']]=totals
    assert len(counts)==7
    delta = [v-u for u,v in zip(counts['recursive_chunk'],counts['chunk_200'])]
    assert delta==[2,10,5,2]
    return dict(input=len(qa),kept=len(kept),threshold=10,values=counts,delta=delta,
                synthetic_page_only=test,queries=len(fake.calls),real_retrieval=False)


def results(b):
    def parse(i):
        return [json.loads(s) for s in b.raw(i).splitlines()]
    earlier = b.raw(5520).decode('utf-8-sig')
    guide = b.raw(5523).decode('utf-8-sig')
    newer = parse(5524)
    assert len({r['task_id'] for r in newer})==len(newer)==2
    comparisons = []
    for result in newer:
        line, = [l for l in earlier.splitlines() if result['task_id'] in l]
        pred,ref = [s.strip() for s in line.split('|')[3:5]]
        comparisons.append([pred,result['model_answer'],ref])
    assert comparisons==[['24000','17000','17'],['3','5','3']]
    assert '50.00%' in earlier and '0.00%' in guide

    inputs = parse(5521)
    assert b.raw(5521)==b.raw(5525)
    details = json.loads(b.raw(5522))
    score = json.loads(b.raw(5526))
    assert score==dict(accuracy=1.,total_count=5,correct_count=5)
    assert details['total_samples']==details['correct_samples']==5 and len(inputs)==5
    assert '5/5' in b.raw(5519).decode('utf-8-sig')
    extra = {}
    for submitted,item in zip(inputs,details['detailed_results'],strict=True):
        assert item['success'] and item['sample_id']==submitted['id']
        func, = item['predicted']
        # Inspect call syntax, never invoke a predicted function.
        call = ast.parse(submitted['result'],mode='eval').body
        assert isinstance(call,ast.Call) and not call.args and ast.unparse(call.func)==func['name']
        args = {kw.arg:ast.literal_eval(kw.value) for kw in call.keywords}
        assert args.items()<=func['arguments'].items()
        allowed = item['expected'][0][func['name']]
        assert all(value in allowed[name] for name,value in func['arguments'].items())
        difference = sorted(set(func['arguments'])-set(args))
        if difference:
            extra[submitted['id']]=difference
    assert extra=={'simple_python_0':['unit']}
    cells = {}
    for i in range(5527,5533):
        row, = sheet(b,i)
        assert row['Model']=='Qwen3-8B (Prompt)'
        cells[i]=dict(width=len(row),na=sum(v=='N/A' for v in row.values()),
                      numeric={k:v for k,v in row.items() if v.endswith('%')})
    assert [v['na'] for v in cells.values()]==[7,28,7,4,8,28]
    assert cells[5531]['numeric']=={'Non-Live Overall Acc':'8.33%','Python Simple AST':'100.00%'}
    assert cells[5532]['numeric']['Overall Acc']=='0.83%'
    return dict(gaia_old_new_reference=comparisons,bfcl_saved=score,extra_fields=extra,sheets=cells)


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS)
        batch.finish(dict(retrieval=retrieval(batch),saved_outputs=results(batch)))
