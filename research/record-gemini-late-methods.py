from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
sources=json.loads((ROOT/'research/manifests/gemini-methods-fsf.json').read_text(encoding='utf-8'))
path=ROOT/'research/reading/gemini-source-records.jsonl'
ids={json.loads(s)['id'] for s in path.read_text(encoding='utf-8').splitlines() if s.strip()}
scopes={
 'gemini-3-pro-method':('3 pages; image3.',['SWE ten single-attempt runs averaged; ScreenSpot extra_high72.7 vs high60.5, feature pending at publication.','Tau2 original three-domain average85.4 differs from repaired90.7 and later airline exclusion.']),
 'gemini-3-5-flash-method':('3 pages; image3.',['OSWorldVerified five-run average100steps differs from later2.0 max-of-three500steps.','Blueprint normalized0–100 is not success rate; May scores differ from later comparisons without full change explanation.']),
 'gemini-3-6-flash-method':('3 pages; images2,3.',['MLE Partial30 two runs per problem; position score is rank percentile with failure0, not medal rate.','H100/256calls/20min per-command budget does not imply uniform total runtime; DeepSWE thinking levels differ.']),
 'gemini-3-7-flash-method':('4 pages; image4.',['OSWorld2.0 max-of-three partial score; pre-Aug8patch; later3.8 explicitly adds batch tool.','LVBench frame budgets differ; HLEVerified revised/filtered set and refusal conditions differ.']),
}
with path.open('a',encoding='utf-8',newline='\n') as f:
    for row in sources:
        if row['name'] not in scopes:continue
        assert row['name'] not in ids
        assert hashlib.sha256((ROOT/row['cache']).read_bytes()).hexdigest()==row['sha256']
        scope,observations=scopes[row['name']]
        record={k:row[k] for k in ['url','cache','sha256']}
        record.update(id=row['name'],date='2026-09-20',reader='root',state='full_document_read',
            scope='All PDF text '+scope+' Other images only rendered, linked materials not read or executed.',
            notes='research/reading/gemini-methods-supplement-primary.md',observations=observations)
        f.write(json.dumps(record,ensure_ascii=False)+'\n')
print('Four methodology readings recorded; FSF sources remain acquired only.')
