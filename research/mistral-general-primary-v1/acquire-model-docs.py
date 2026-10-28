from acquire import S,batch
import json
existing={'https://docs.mistral.ai/models/mistral-small-3-2-25-06','https://docs.mistral.ai/models/mistral-medium-3-1-25-08'}
links=json.loads((S/'overview-links.json').read_bytes())['links']
selected=[u for u in links if any('/models/mistral-'+n+'-' in u for n in ['small','medium','large']) and u not in existing]
assert len(selected)==14
batch([('doc-'+u.rsplit('/',1)[1],u) for u in selected],'model-docs-acquired')
