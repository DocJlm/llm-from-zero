"""Freeze a source whose complete article text was actually read in web tool."""
from pathlib import Path
from urllib.request import Request,urlopen
from hashlib import sha256
import json

root=Path(__file__).resolve().parents[1]
url='https://developers.googleblog.com/the-next-chapter-of-the-gemini-era-for-developers/'
path=root/'.references/google-primary/gemini/launch-20260920/gemini-2-launch.html'
path.parent.mkdir(parents=True,exist_ok=True)
assert not path.exists()
with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-research/1.0'}),timeout=60) as response:
    raw=response.read();resolved=response.url
path.write_bytes(raw)
record=dict(id='gemini-2-launch',url=url,resolved_url=resolved,cache=path.relative_to(root).as_posix(),
            sha256=sha256(raw).hexdigest(),date='2026-09-20',reader='root',state='full_article_text_read',
            scope='Full web article lines15-83 and navigation text read. Embedded videos not played; linked docs/notebooks/products not read or run; HTML frozen separately.',
            notes='research/reading/gemini-2-launch-primary.md',
            observations=['Native output modalities only early testers at launch, not all public endpoints.',
                          'SWE51.8 uses hundreds of candidates/tools/tests/model selection; no single-call baseline inferred.',
                          'Live interruption and VAD are system interface behavior, no unpublished full training recipe.'])
with (root/'research/manifests/gemini-2-launch.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
ledger=root/'research/reading/gemini-source-records.jsonl'
assert not any(json.loads(line)['id']==record['id'] for line in ledger.read_text(encoding='utf-8').splitlines())
with ledger.open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
print(json.dumps(record,ensure_ascii=False))
