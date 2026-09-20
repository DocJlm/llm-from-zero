from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
sources=json.loads((ROOT/'research/manifests/gemini-original-flash.json').read_text(encoding='utf-8'))
path=ROOT/'research/reading/gemini-source-records.jsonl'
old=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
with path.open('a',encoding='utf-8',newline='\n') as f:
    for source in sources:
        assert source['name'] not in {x['id'] for x in old}
        assert hashlib.sha256((ROOT/source['cache']).read_bytes()).hexdigest()==source['sha256']
        card=source['name'].endswith('card')
        record={k:source[k] for k in ['url','cache','sha256']}
        record.update(id=source['name'],date='2026-09-20',reader='root',state='full_document_read',
            scope=('All6 card text pages and images4,5.' if card else 'All3 methodology text pages and image3; images1/2 only rendered, not separately viewed.')+' No linked benchmark, third-party report, model/API or media execution.',
            notes='research/reading/gemini-current-cards-primary.md',
            observations=(['Based on3Pro, but no exact architecture counts/recipe; card template says Pro Image without evidence of that dependency.',
                          'Flash stronger on some code/tool tests but weaker on others; FSF inferred from Pro assessment, not all rerun.'] if card else
                         ['Tau2 includes fixed Airline, unlike later3.1 method; user simulator and prompts differ.',
                          'ScreenSpotPro GPT uses Python, Gemini ultra_high; five SWE runs averaged not majority, FACTS suite not older grounding.']))
        f.write(json.dumps(record,ensure_ascii=False)+'\n')
p=ROOT/'research/reading/gemini-primary-inbox.md'
t=p.read_text(encoding='utf-8').replace('以及补充依赖3.5/3.6/3.7 Flash卡','以及补充依赖3 Flash、3.5/3.6/3.7 Flash卡').replace('3.1 Pro与3.8 Flash的独立评测方法','3 Flash、3.1 Pro与3.8 Flash的独立评测方法')
p.write_text(t,encoding='utf-8')
print('Two full readings recorded; thirteen independent Gemini source records in total.')
