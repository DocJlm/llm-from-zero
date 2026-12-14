"""Check the units of four tables and one Q&A file. Emit aggregate statistics only."""
from collections import Counter,defaultdict
import csv
from decimal import Decimal
from io import StringIO
import json
import re

import numpy as np

from systems_attachment_evidence import Attachments,cache,media

IDS = [2682,2737,2962,4588,5740]
PREVIOUS = media.MAN/"llm-cookbook-sprite-split-20261214.json"
PIN = "715813f4805b2149ccc2f1e4d02d39b7fbbae7ea18cb4cdacc3773e603fa919d"


def csv_rows(b,i,key):
    fields,*rows = csv.reader(StringIO(b.raw(i).decode('utf-8-sig')))
    if i==5740:
        assert len(rows)==41 and rows.pop()==[]
    assert len(fields)==len(set(fields))
    result = [dict(zip(fields,row,strict=True)) for row in rows]
    assert not any(not v.strip() for r in result for v in r.values())
    assert len({r[key] for r in result})==len(result)
    return result


def questions(b):
    q = [json.loads(s) for s in b.raw(2962).splitlines()]
    assert len(q)==1400 and all(set(r)=={'question','answer'} for r in q)
    assert len({(r['question'],r['answer']) for r in q})==1400
    bad = [n for n,r in enumerate(q,1) if not r['question'].strip()]
    assert bad==[951,1385,1386,1387,1388,1389]
    assert [n for n,r in enumerate(q,1) if not r['answer'].strip()]==[951]
    assert sum(r['question']=='' for r in q)==2
    items = defaultdict(list)
    for n,r in enumerate(q,1):
        if n not in bad:
            items[r['question'].strip()].append(n)
    duplicate = sorted(v for v in items.values() if len(v)>1)
    assert len(items)==1392 and duplicate==[[1347,1378],[1374,1392]]
    assert all(q[x-1]['answer']!=q[y-1]['answer'] for x,y in duplicate)
    hold = set(np.random.Generator(np.random.PCG64(123)).permutation(len(q))[:140]+1)
    crossed = [pair for pair in duplicate if sum(i in hold for i in pair)==1]
    assert crossed==[[1374,1392]] and hold.intersection(bad)=={1385}
    cells = notebook(b,2953)
    assert b.used[2953]['sha256']=='b25bc54b312acc300fe812ca213f151451f0f12cf505595d9787f2fae078149c'
    assert 'lamini_docs.jsonl' in cells[45] and 'batch_size=1' in cells[58]
    assert 'test_size=0.1, shuffle=True, seed=123' in cells[63]
    assert 'lamini/lamini_docs' in cells[66]
    class Echo:
        eos_token = None
        def __call__(self,text,**kwargs):
            seen.append(text)
            return {'input_ids':np.zeros((1,len(text)),dtype=np.uint8)}
    seen = []
    scope = dict(tokenizer=Echo())
    exec(cells[56],scope)
    f = scope['tokenize_function']
    outputs = [f(dict(question=['甲','乙'][:n],answer=['一','二'][:n])) for n in (1,2)]
    assert seen==['甲一']*4 and all(z['input_ids'].shape==(1,2) for z in outputs)
    return dict(empty_after_strip=bad,groups=len(items),duplicates=duplicate,
                numpy_holdout_overlap=crossed,synthetic_batch_text=seen,datasets_split=False)


def notebook(b,i):
    return [''.join(c['source']) for c in json.loads(b.raw(i))['cells']]


def check(b):
    staff = csv_rows(b,2682,'EmployeeID')
    assert len(staff)==6284 and ".replace(' ', '')" in notebook(b,2674)[6]
    changed = sum(any(' ' in v for v in r.values()) for r in staff)
    assert changed==5589
    jobs = [r['job_title'] for r in staff]
    assert sum(' ' in v for v in jobs)==4245 and len(set(jobs))==len({v.replace(' ','') for v in jobs})==47
    clothes = csv_rows(b,2737,'')
    assert [int(r['']) for r in clothes]==list(range(1000))
    assert len({r['name'] for r in clothes})==988 and len({r['description'] for r in clothes})==996
    queries = notebook(b,2732)
    assert 'similarity_search(query)' in queries[18] and 'list all your shirts' in queries[30]
    whole = {i for i,r in enumerate(clothes) if re.search(r'\bshirts?\b',r['name'],re.I) and
             re.search(r'\bUPF\b',r['description'],re.I)}
    part = {i for i,r in enumerate(clothes) if 'shirt' in r['name'].lower() and 'upf' in r['description'].lower()}
    assert whole<part and len(whole)==11 and len(part)==12
    orders = csv_rows(b,4588,'Customer ID')
    src = b.raw(4592).decode()
    assert 'season_total = len(season_data)' in src and ".index.unique())" in src
    assert len(orders)==3900 and all(r['Discount Applied']==r['Promo Code Used'] for r in orders)
    seasons = {}
    for key in sorted({r['Season'] for r in orders}):
        indexes = [i for i,r in enumerate(orders) if r['Season']==key]
        seasons[key]=[len(indexes),sum(int(orders[i]['Purchase Amount (USD)']) for i in indexes),
                      len(indexes)/len(set(indexes))]
    assert seasons=={'Fall':[975,60018,1],'Spring':[999,58679,1],'Summer':[955,55777,1],'Winter':[971,58607,1]}
    assert sum(row[1] for row in seasons.values())==233081
    sales = csv_rows(b,5740,'customer_id')
    assert 'price（价格）' in b.raw(5733).decode()
    days = Counter(r['date'] for r in sales)
    assert len(days)==20 and set(days.values())=={2}
    assert len(sales)==40 and sum(int(r['quantity']) for r in sales)==140
    sums = [sum(Decimal(r['price'])*(int(r['quantity']) if multiply else 1) for r in sales)
            for multiply in [False,True]]
    assert sums==[Decimal('16343.60'),Decimal('29899.60')]
    return dict(staff_affected=changed,match_counts=[len(whole),len(part)],question_groups=questions(b),
                seasons=seasons,hypothetical_totals=[format(v,'.2f') for v in sums],numpy=np.__version__)


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
