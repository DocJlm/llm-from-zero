from acquire import *
rev=json.loads((D/'acquisition-code.json').read_bytes())['revision']
paths=['src/transformers/cache_utils.py','src/transformers/loss/loss_utils.py','src/transformers/convert_slow_tokenizer.py']
rows=batch([('transformers/'+p,'https://raw.githubusercontent.com/huggingface/transformers/'+rev+'/'+p) for p in paths]);put('acquisition-boundaries.json',rows)
