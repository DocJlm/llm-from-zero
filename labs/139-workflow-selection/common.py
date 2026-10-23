"""Original offline lab helpers. Existing output directories are never overwritten."""
from pathlib import Path
import hashlib,json,re

def encoded(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf8')
def digest(obj):return hashlib.sha256(encoded(obj)).hexdigest()
def file_sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,obj):
    with Path(path).open('xb') as f:f.write(encoded(obj))
def lines(path,rows):
    with Path(path).open('xb') as f:
        for row in rows:f.write(encoded(row))
def load(path):return json.loads(Path(path).read_bytes())
def read_lines(path):return [json.loads(s) for s in Path(path).read_text(encoding='utf8').splitlines()]
def fresh(path):
    p=Path(path)
    if p.exists():raise ValueError('Output already exists; preserve it and choose another output path.')
    p.mkdir(parents=True);return p
def text_units(text):return re.findall(r'[A-Za-z_][A-Za-z_0-9]*|-?\d+|[^\s]',text)

# A fixed pedagogical vocabulary, not any vendor's tokenizer. Reserve to512.
words=['PAD','BOS','EOS','QUERY','CURRENT','FUTURE','LATEST','TARGET','OBS','CALL','RESULT','DOC','REV','VALUE','TIME','SOURCE','END','NULL','FILL','ANSWER','base','delta','unavailable','target','other','status','value','evidence','revision','answer','refuse','null','{','}','[',']',':',',','"']
words += [str(i) for i in range(-64,129)]+['d'+str(i) for i in range(12)]+['src'+str(i) for i in range(12)]+['c'+str(i) for i in range(4)]
assert len(words)==len(set(words))
VOCAB=words+['RESERVED_'+str(i) for i in range(512-len(words))]
INDEX={x:i for i,x in enumerate(VOCAB)}
def encode(tokens):
    if any(t not in INDEX for t in tokens):raise ValueError('Unknown pedagogical token')
    return [INDEX[t] for t in tokens]
def decode(ids):
    if any(type(i) is not int or not 0<=i<len(VOCAB) for i in ids):raise ValueError('Invalid vocabulary ID')
    return [VOCAB[i] for i in ids]
