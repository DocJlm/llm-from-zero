"""Encode the same two harmless code holes with two exact upstream tokenizers."""
from hashlib import sha256
import json
from pathlib import Path
from tokenizers import Tokenizer
import tokenizers

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / 'labs/188-code-hole'
SPELLING = {'santacoder':'-', 'starcoder2-3b':'_'}


def measure():
    manifest = json.loads((ROOT/'research/manifests/bigcode-fim-20261115.json').read_bytes())
    cases = json.loads((LAB/'cases.json').read_bytes())
    rows = []
    for entry in manifest['models']:
        name = entry['repo'].split('/')[-1]
        if name not in SPELLING:
            continue
        snapshot = ROOT / manifest['snapshot'] / name
        for f in entry['files']:
            assert sha256((snapshot/f['path']).read_bytes()).hexdigest()==f['sha256']
        tokenizer = Tokenizer.from_file(str(snapshot/'tokenizer.json'))
        tokenizer.no_truncation()
        tokenizer.no_padding()
        for case in cases:
            for delimiter in '-_':
                marks = [f'<fim{delimiter}{part}>' for part in ('prefix','suffix','middle')]
                pieces = [marks[0],case['prefix'],marks[1],case['suffix'],marks[2]]
                text = ''.join(pieces)
                encoded = tokenizer.encode(text,add_special_tokens=False)
                matches = []
                offset = 0
                for i,piece in enumerate(pieces):
                    stop = offset+len(piece)
                    if i % 2 == 0:
                        indexes = [j for j,(start,end) in enumerate(encoded.offsets) if end>offset and start<stop]
                        matches.append(dict(text=piece,positions=indexes,ids=[encoded.ids[j] for j in indexes]))
                    offset = stop
                assert tokenizer.decode(encoded.ids, skip_special_tokens=False)==text
                native = delimiter==SPELLING[name]
                for marker in matches:
                    assert (len(marker['ids'])==1 and tokenizer.id_to_token(marker['ids'][0])==marker['text'])==native
                rows.append(dict(model=name,revision=entry['revision'],case=case['id'],delimiter=delimiter,
                                 native=native,text=text,ids=encoded.ids,pieces=encoded.tokens,
                                 offsets=encoded.offsets,markers=matches))
    assert len(rows)==8
    (LAB/'encodings.json').write_bytes((json.dumps(rows,indent=2,ensure_ascii=False)+'\n').encode())
    print(tokenizers.__version__,[(r['model'],r['case'],r['delimiter'],len(r['ids'])) for r in rows])


if __name__=='__main__':
    measure()
