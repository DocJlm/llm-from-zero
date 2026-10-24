from acquire import *
rev=json.loads((D/'acquisition-code.json').read_bytes())['revision'];p='src/transformers/conversion_mapping.py'
put('acquisition-mapping.json',batch([('transformers/'+p,'https://raw.githubusercontent.com/huggingface/transformers/'+rev+'/'+p)]))
