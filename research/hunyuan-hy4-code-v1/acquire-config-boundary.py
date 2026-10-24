from acquire import *
rev=json.loads((D/'acquisition-code.json').read_bytes())['revision'];p='src/transformers/configuration_utils.py'
put('acquisition-config-boundary.json',batch([('transformers/'+p,'https://raw.githubusercontent.com/huggingface/transformers/'+rev+'/'+p)]))
