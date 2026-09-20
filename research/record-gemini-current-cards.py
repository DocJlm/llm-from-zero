"""Record already completed reading, retaining the acquisition manifests as received."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
primary=json.loads((ROOT/'research/manifests/gemini-primary.json').read_text(encoding='utf-8'))['files']
extra=json.loads((ROOT/'research/manifests/gemini-current-cards-supplement.json').read_text(encoding='utf-8'))
sources={Path(r['cache']).name:r for r in primary+extra}
records=[
 ('gemini-3-pro-card.html','gemini-3-pro-card','All 10 PDF text pages, images 5,8,10. The .html cache is PDF bytes.',[
  'New-base sparse MoE, counts undisclosed; image/multilingual violations and refusal did not all improve.',
  'Terminal2.0 54.2 differs from 3.1 comparison 56.9; SimpleQA Verified differs from historical F1.']),
 ('gemini-3-1-pro-card.html','gemini-3-1-pro-card','Complete visible HTML main text and all tables, lines 122–292.',[
  '1M MRCR unchanged26.3 despite shorter-context gain; preview model identifier matters.',
  'FSF normalized REBench1.27 is not accuracy; Deep Think worse for some cost-normalized cyber tasks.']),
 ('gemini-3-8-flash-card.html','gemini-3-8-flash-card','Complete visible HTML main text and all tables.',[
  '3.8 FSF inference relies on3.7 assessment rather than full rerun.',
  'Multilingual violations+5.4pp and refusal+1.1pp worsen; overall-similar does not mean every measure improves.']),
 ('gemini-3-7-flash-card.pdf','gemini-3-7-flash-card','All9 PDF text pages; images4,5,7,8,9.',[
  'Knowledge cutoffs vary by domain; August OSWorld47.9 differs from September comparison50.6.',
  'Alert threshold and CCL remain distinct; detailed FSF report still unread.']),
 ('gemini-3-6-flash-card.pdf','gemini-3-6-flash-card','All7 PDF text pages; physical images4,6,7.',[
  '1M MRCR54.0 vs26.6; method document not yet read.',
  'Independent red team here is outside model-development team within Google, not external to company.']),
 ('gemini-3-5-flash-card.pdf','gemini-3-5-flash-card','All7 PDF text pages; images4,6.',[
  'Based on3Flash; MRCR1M26.6 vs3.1Pro26.3 does not show broad long-context leap.',
  'Multiweek workflow intended use has no matching multiweek completion study in card.']),
 ('gemini-3-1-pro-methodology','gemini-3-1-pro-methodology','All3 PDF text pages; image3.',[
  'SWE averages10/5 independent runs, not pass@10; harness fixes raise score .6pp.',
  'Tau2 excludes airline, uses adjusted prompts; MMMUPro is average of two variants.']),
 ('gemini-3-8-flash-methodology.pdf','gemini-3-8-flash-methodology','All4 PDF text pages; image4.',[
  'OSWorld max of3 runs, partial score,500 steps,batch tool,pre-Aug8patch; default pass1 has exceptions.',
  'LVBench agentic protocol remains unspecified; HLEVerified revised/filtered1811 differs from original HLE.']),
]
path=ROOT/'research/reading/gemini-source-records.jsonl'
old=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
assert not set(r['id'] for r in old)&set(r[1] for r in records)
with path.open('a',encoding='utf-8',newline='\n') as f:
    for filename,identity,scope,observations in records:
        row=sources[filename];raw=(ROOT/row['cache']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row['sha256'],filename
        record=dict(id=identity,url=row['url'],cache=row['cache'],sha256=row['sha256'],
            date='2026-09-20',reader='root',state='full_document_read',scope=scope+' Linked reports, benchmarks and media not implicitly read or run.',
            notes='research/reading/gemini-current-cards-primary.md',observations=observations)
        f.write(json.dumps(record,ensure_ascii=False)+'\n')
print('Recorded eight previously completed readings; acquisition snapshots unchanged.')
