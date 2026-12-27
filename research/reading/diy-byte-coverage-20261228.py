"""Exhaust a specified interval of single-codepoint inputs. No training or downloads."""
from collections import Counter,defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
from unicodedata import normalize,unidata_version
import tokenizers


SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
LAB=ROOT/'labs/20-text-tokenization'
SOURCE='coursework/assignment3-scaling/tokenizer.json'
sys.path.insert(0,str(LAB))
import text_tokenization as lab


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def glyphs():
    # Fixed ByteLevel mapping: preserve visible byte values and enumerate the others.
    visible=set(range(33,127))|set(range(161,173))|set(range(174,256))
    missing=iter(range(256,512))
    return [chr(i if i in visible else next(missing)) for i in range(256)]


def build_tables(data,tok):
    model=data['model']
    assert model['type']=='BPE' and not model['byte_fallback'] and not model['fuse_unk']
    assert not model['ignore_merges'] and model['dropout'] is None
    assert data['normalizer']=={'type':'NFKC'} and data['pre_tokenizer']['add_prefix_space']
    assert data['post_processor'] is None
    symbols=glyphs()
    assert len(set(symbols))==256 and set(symbols)==set(tok.pre_tokenizer.alphabet())
    vocab=model['vocab']
    assert len(vocab)==tok.get_vocab_size(False)==tok.get_vocab_size(True)==50257
    assert set(vocab.values())==set(range(50257))
    assert {e['id'] for e in data['added_tokens']}==set(range(5))
    assert all(vocab[e['content']]==e['id'] and e['special'] for e in data['added_tokens'])
    assert vocab[model['unk_token']]==1
    base={i:vocab[k] for i,k in enumerate(symbols) if k in vocab}
    assert len(base)==178 and set(base.values())==set(range(5,183))
    assert set(range(128,192))-base.keys()=={151,178,188}
    merges={}
    for i,(a,b) in enumerate(model['merges'],183):
        assert max(vocab[a],vocab[b])<i==vocab[a+b]
        merges[vocab[a],vocab[b]]=i
    assert len(merges)==50074
    return base,merges,symbols


def encode(raw,base,merges):
    seq=[base.get(i,1) for i in raw]
    while True:
        choices=[(merges[p],i) for i,p in enumerate(zip(seq,seq[1:])) if p in merges]
        if not choices:return tuple(seq)
        new,i=min(choices)
        seq[i:i+2]=[new]


def cases(src):
    assert digest(src)=='7d05487da977e78716bb49a2299bbee7261787994b62893c411c4120dc9af0f6'
    tok=tokenizers.Tokenizer.from_file(str(src))
    base,merges,symbols=build_tables(json.loads(src.read_bytes()),tok)
    own,_=lab.train_records(json.loads((LAB/'corpus.json').read_bytes()))
    groups=defaultdict(list)
    positions=Counter()
    counts=Counter()
    examples={}
    chain=sha256()
    for i in range(0x4e00,0xa000):
        letter=chr(i)
        assert normalize('NFKC',letter)==letter==tok.normalizer.normalize_str(letter)
        raw=letter.encode()
        assert len(raw)==3 and raw[0] in base
        pieces=tok.pre_tokenizer.pre_tokenize_str(letter)
        assert pieces==[(''.join(symbols[i] for i in b' '+raw),(0,1))]
        seq=tuple(tok.encode(letter).ids)
        assert seq==encode(b' '+raw,base,merges)
        groups[seq].append(letter)
        positions[tuple(n for n,v in enumerate(raw,1) if v not in base)]+=1
        counts[seq.count(1)]+=1
        decoded=tok.decode(list(seq),skip_special_tokens=False)
        assert (decoded==' '+letter)==(1 not in seq)
        ours=own.encode(letter)
        assert ours==list(raw) and own.decode(ours)==letter
        chain.update((str(i)+' '+','.join(map(str,seq))+'\n').encode())
        if letter in '狗狼狲史受伀岗学字':
            examples[letter]=dict(bytes=raw.hex(),ids=list(seq),rawResult=decoded,
                defaultDecode=tok.decode(list(seq)),lab20=ours)
    for case in examples.values():
        case['candidates']=''.join(groups[tuple(case['ids'])])
    # E4 B8..BF, then E5..E9 with 64 continuations each. The third byte has 64 choices.
    assert positions=={():312*61,(2,):16*61,(3,):312*3,(2,3):16*3}
    assert counts=={0:19032,1:1912,2:48}
    sizes=Counter(map(len,groups.values()))
    assert sizes=={1:312*61+61,3:312+5*61+1,9:5}
    assert sum(len(v) for v in groups.values() if len(v)>1)==1899
    assert sum(1 in seq and len(v)==1 for seq,v in groups.items())==61
    assert sum(counts.values())==20992 and len(groups)==19716
    assert examples['狗']['candidates']=='狗狲狼'
    assert examples['伀']['candidates']=='伀' and len(examples['岗']['candidates'])==9
    return dict(vocabulary=50257,special=5,byteSymbols=len(base),merges=len(merges),
          absentContinuationHex=[format(i,'02X') for i in range(128,192) if i not in base],
          characters=sum(counts.values()),unknowns={str(k):v for k,v in sorted(counts.items())},
          groupSizes={str(k):v for k,v in sorted(sizes.items())},uniqueIds=len(groups),
          ambiguousInputs=1899,singletonWithUnknown=61,exactWithoutUnknown=counts[0],
          bestUniformLookup=str(Fraction(len(groups),sum(counts.values()))),examples=examples,
          sequenceDigest=chain.hexdigest())


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    src=Path(sys.argv[1]) if len(sys.argv)==2 else ROOT/'.references/datawhalechina/diy-llm'/SOURCE
    result=dict(program=digest(SELF),source=digest(src),tokenizers=tokenizers.__version__,
          unicode=unidata_version,python=sys.version.split()[0],
          local={s:digest(LAB/s) for s in ('text_tokenization.py','corpus.json')},comparison=cases(src))
    dest=SELF.with_suffix('.json')
    if not dest.exists():dest.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    assert result==json.loads(dest.read_bytes())
    print({k:v for k,v in result['comparison'].items() if k!='examples'})
