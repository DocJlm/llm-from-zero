"""Replay an actual reader package and inspect two earlier partial exercise records."""
from collections import Counter,defaultdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZipFile

from packaging.requirements import Requirement
from tokenizers import Tokenizer
from tokenizers.pre_tokenizers import ByteLevel
from part17_reader_zip import HERE,ROOT,digest,read,write

R = HERE.parent
M = R/'manifests/datawhalechina--diy-llm.json'
manifest = read(M)
assert manifest['commit']=='3afe8d3883167c1417d796f50c24e1f039f34a01'
inventory = {r['path']:r for r in manifest['files']}
used = {}


def source(name):
    path = 'coursework/'+name
    r = inventory[path]
    data = (ROOT/'.references'/manifest['repository']/path).read_bytes()
    assert len(data)==r['bytes']
    from hashlib import sha1
    assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==r['blob_sha']
    used[name] = dict(blob=r['blob_sha'],bytes=len(data),sha256=sha256(data).hexdigest())
    return data


def requirements():
    text = source('assignment2-systems/requirements.txt').decode()
    project = tomllib.loads(source('assignment2-systems/pyproject.toml').decode())
    lines = text.splitlines()
    declarations = [s for s in lines if not s.lstrip().startswith('#')]
    assert declarations[0]=='-e .'
    groups = []
    hashes = set()
    for line in declarations[1:]:
        if line.strip().startswith('--hash='):
            m = re.fullmatch(r'    --hash=sha256:([a-f0-9]{64})( \\)?',line)
            assert m and m[1] not in hashes
            hashes.add(m[1])
            groups[-1][1]+=1
            groups[-1][2]=bool(m[2])
        else:
            assert line.endswith(' \\') and (not groups or not groups[-1][2])
            dep = Requirement(line[:-2])
            pin, = dep.specifier
            assert pin.operator=='=='
            groups.append([dep,0,True])
    assert not groups[-1][2] and all(n for _,n,_ in groups)
    names = {d.name for d,_,_ in groups}
    deps = {Requirement(v).name for v in project['project']['dependencies']}
    assert {'torch','torchvision','pytest'}<=deps
    assert 'torch' in names and not {'torchvision','pytest'}&names
    assert len(names)==len(groups)==82 and len(hashes)==551 and len(lines)==759
    return dict(lines=len(lines),comments=len(lines)-len(declarations),pins=len(groups),
                marked=sum(d.marker is not None for d,_,_ in groups),
                hashes=len(hashes),hash_count_histogram=dict(sorted(Counter(n for _,n,_ in groups).items())),
                explicit_unpinned=sorted(deps-names),editable=True,downloaded=False)


def tokenizer():
    data = source('assignment3-scaling/tokenizer.json')
    same = source('assignment1-basics/Assignment1_Ablations/tokenizer.json')
    other = source('assignment1-basics/bpe_tokenizer/tokenizer.json')
    assert same==data and data!=other and json.loads(data)==json.loads(other)
    spec = json.loads(data)
    model = spec['model']
    vocab = model['vocab']
    merges = model['merges']
    assert len(vocab)==50257 and sorted(vocab.values())==list(range(50257))
    assert spec['normalizer']=={'type':'NFKC'} and spec['pre_tokenizer']['add_prefix_space']
    assert not model['byte_fallback'] and vocab[model['unk_token']]==1
    byte = set(ByteLevel.alphabet())
    assert len(byte)==256 and len(byte&vocab.keys())==178
    special = {r['content'] for r in spec['added_tokens']}
    assert len(special)==5 and all(vocab[r['content']]==r['id'] for r in spec['added_tokens'])
    assert sorted(vocab[s] for s in special|byte.intersection(vocab))==list(range(183))
    assert len(merges)==50074
    for j,(a,b) in enumerate(merges,183):
        assert max(vocab[a],vocab[b])<j and vocab[a+b]==j
    t = Tokenizer.from_str(data.decode())
    groups = defaultdict(list)
    hist = Counter()
    for cp in range(0x4e00,0xa000):
        symbol = chr(cp)
        assert t.normalizer.normalize_str(symbol)==symbol
        ids = tuple(t.encode(symbol).ids)
        hist[ids.count(1)]+=1
        groups[ids].append(cp)
    assert hist=={0:19032,1:1912,2:48} and len(groups)==19716
    assert all(1 in ids or len(values)==1 for ids,values in groups.items())
    shared = sum(len(values)>1 for values in groups.values())
    assert shared==623 and max(map(len,groups.values()))==9
    samples = {word:t.encode(word).ids for word in ['岗','弼','甲','相机','hello',' hello','é','e\u0301','\x01']}
    assert samples['岗']==samples['弼']==[149,139,1,1]
    assert samples['hello']==samples[' hello']==[2492]
    assert samples['é']==samples['e\u0301']==[49306]
    assert samples['\x01']==[149,1]
    return dict(vocab=len(vocab),pairs=len(merges),base_byte_symbols=178,special=5,
                range_end_exclusive=['4E00','A000'],tested=sum(hist.values()),unknown=dict(sorted(hist.items())),
                sequences=len(groups),multiple_inputs=shared,max_size=9,samples=samples)


def paper(work):
    book = ROOT/'docs/zh-cn/papers/attention-all-you-need.md'
    note = book.read_text('utf8')
    path = 'labs/transformer-basics/transformer-basics.zip'
    package = ROOT/'docs/public'/path
    assert '/'+path in note
    for mode in ('normal','pages'):
        data = (work/mode/'zh-cn/papers/attention-all-you-need.html').read_text('utf8')
        assert 'href="/llm-from-zero/'+path+'"' in data
        report = read(HERE/('routes-'+('pages-' if mode=='pages' else '')+'downloads.json'))
        entry, = [row for row in report['files'] if row['path']==path]
        assert entry['sha256']==digest(package)
    directory = 'labs/27-multihead-position'
    scripts = ['multihead_position.py','check_examples.py']
    cmds = [[directory+'/'+scripts[0],'--out',directory+'/runs/paper'],[directory+'/'+scripts[1]]]
    assert all('python -X utf8 '+' '.join(cmd) in note for cmd in cmds)
    sources = {}
    with TemporaryDirectory(dir=work) as sub, ZipFile(package) as archive:
        root = Path(sub)/'transformer-basics'
        for suffix in scripts+['validation/default/report.json']:
            member = 'transformer-basics/'+directory+'/'+suffix
            raw = archive.read(member)
            assert raw==(ROOT/directory/suffix).read_bytes()
            dest = root/directory/suffix
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(raw)
            sources[suffix]=digest(dest)
        logs = []
        for cmd in cmds:
            p = subprocess.run([sys.executable,'-B','-X','utf8',*cmd],cwd=root,
                               capture_output=True,check=True,timeout=40)
            logs.append((p.stdout+p.stderr).decode())
        tests = int(re.search(r'Ran (\d+) tests',logs[1])[1])
        assert logs[1].strip().endswith('OK') and tests>0
        saved = read(root/directory/'validation/default/report.json')
        fresh = read(root/directory/'runs/paper/report.json')
        assert json.loads(logs[0])==fresh
        versions = [result['reproduction'].pop('python') for result in [saved,fresh]]
        assert fresh==saved
        m = fresh['multihead']
        numbers = [m[k] for k in ['projection_parameters_without_bias','score_entries','fused_vs_explicit_max_difference']]
        assert numbers==[64,18,0]
        return dict(package=digest(package),sources=sources,article=digest(book),tests=tests,
                    versions=versions,values=numbers,match_except_python_version=True)


if __name__=='__main__':
    assert __debug__
    result=dict(requirements=requirements(),tokenizer=tokenizer(),cpu=paper(Path(sys.argv[1])),
                versions={name:version(name) for name in ('packaging','tokenizers')},
                inputs=used,manifest=digest(M),script=digest(Path(__file__)),reading_credit_added=0)
    write(HERE/(Path(__file__).stem+'.json'),result)
    print(result['cpu'],result['requirements'])
