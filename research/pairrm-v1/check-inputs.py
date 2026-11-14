"""Compare original serialized tokenizer output with each measured unpadded input."""
from pathlib import Path
import hashlib
import struct
import json
from tokenizers import Tokenizer

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
lab=ROOT/'labs/187-answer-order'
tokenizer=Tokenizer.from_file(str(ROOT/'.references/pairrm-20261114/model/tokenizer.json'))
stored_pad=tokenizer.padding
tokenizer.no_padding()
cases={c['id']:c for c in json.loads((lab/'prompts.json').read_bytes())}
rows=json.loads((lab/'comparisons.json').read_bytes())
for r in rows:
    c=cases[r['prompt']]
    texts=['<|source|>'+c['instruction'],'<|candidate1|>'+c['answers'][r['left']],
           '<|candidate2|>'+c['answers'][r['right']]]
    ids=[n for text in texts for n in tokenizer.encode(text).ids]
    assert len(ids)==r['tokens'] and r['tokens']<256
    assert hashlib.sha256(struct.pack('<'+'I'*len(ids),*ids)).hexdigest()==r['ids_sha256']
result=dict(actual_rows=len(rows),exact_hashes=len(rows),serialized_padding=stored_pad,
    scope='Disabled per-segment padding when verifying unpadded concatenated IDs. All inputs fit the limit. Native published tokenizer IDs match every measured pair despite the Mistral regex advisory from the local Transformers loader.')
(HERE/'tokenizer-check.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result['exact_hashes'])
