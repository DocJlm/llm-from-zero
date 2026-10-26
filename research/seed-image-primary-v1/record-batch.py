from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent;R=D.parents[1]
batch=D/sys.argv[1];rows=json.loads(batch.read_bytes());journal=D/'reading-progress.jsonl'
old=[json.loads(x) for x in journal.read_text('utf-8').splitlines()] if journal.exists() else []
assert len({x['id'] for x in old+rows})==len(old)+len(rows)
index={x['name']:x for x in json.loads((D/'pdf-index.json').read_bytes())['documents']}
for row in rows:
    assert row['observation'].strip() and row['status'] in ['full_report_read','report_range_read','official_page_text_read','official_page_partial_read','full_disclosure_read']
    if row['source'] in index:
        assert all(1<=p<=index[row['source']]['pages'] for p in row['pages'])
        assert set(row.get('original_pages_viewed',[]))<=set(row['pages'])
with journal.open('a',encoding='utf-8',newline='\n') as f:
    for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print(json.dumps({'batch':batch.name,'new_observations':len(rows),'total_observations':len(old)+len(rows)}))
