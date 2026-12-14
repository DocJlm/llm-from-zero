"""Confirm source identity and replay Lab20 out of the archive in a fresh directory."""
from collections import Counter
from hashlib import sha1,sha256
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,read,write,digest

D = ROOT/'research'
M = D/'manifests'
S = ROOT/'.references'
SEARCH = M/'p2s-public-labels-20261214.json'
PREVIOUS = HERE/'scope-exercises-20261214.json'


def checked(path,entry):
    data = path.read_bytes()
    assert len(data)==entry['bytes']
    assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==entry['blob_sha']
    return data.decode('utf-8-sig')


def discovery():
    sources = read(SEARCH)
    team = read(M/'datawhalechina--learn-python-the-smart-way-v2.json')
    other = read(M/'p2s-assignment-witnesses-20261212.json')
    texts = []
    for url in sources['files']:
        prefix,owner,repo,segment,ref,name = url.removeprefix('https://').split('/',5)
        assert prefix=='github.com' and segment=='blob'
        if owner=='datawhalechina':
            assert team['repository']==owner+'/'+repo and team['commit']==ref
            entry, = [v for v in team['files'] if v['path']==name]
            path = S/owner/repo/name
        else:
            revision = other['github'][owner+'/'+repo]
            assert revision['commit']==ref
            entry, = [v for v in revision['files'] if v['path']==name]
            path = ROOT/other['snapshot_root']/entry['local']
            assert digest(path)==entry['sha256']
        texts.append(checked(path,entry))
    ids = re.findall('datawhale_p2s/homework/([0-9a-f]{24})',texts[0])
    assert len(texts)==13 and len(set(ids))==6
    tests = sources['checks']
    assert sorted(ids)==sorted(t['q'] for t in tests[:6])
    for t in tests[:7]:
        assert t['returned']==[0]
        for word in t['q'].split():
            assert word in texts[0]
    found = [[i for i,s in enumerate(texts) if q in s]
             for q in ('datawhale_p2s','hydro.ac/d/datawhale_p2s/p/')]
    assert found==[sorted(t['returned']) for t in tests[7:]]
    assert not any(q in s for q in ids for s in texts[1:])
    return dict(requests=digest(SEARCH),files=len(texts),course_ids=len(ids),specific_links=found[1],
                original_exercise_retrieved=False)


def run(work):
    dep = read(PREVIOUS)
    package = 'labs/text-language/text-language.zip'
    full = ROOT/'docs/public'/package
    for mode in ('','pages-'):
        table = read(HERE/('routes-'+mode+'downloads.json'))
        row, = [r for r in table['files'] if r['path']==package]
        assert row['sha256']==digest(full)
    prefix = 'labs/20-text-tokenization'
    sources = {}
    with TemporaryDirectory(dir=work) as tmp, ZipFile(full) as archive:
        folder = Path(tmp)/prefix
        folder.mkdir(parents=True)
        for p in archive.namelist():
            if not p.startswith('text-language/'+prefix+'/'):
                continue
            name = Path(p).name
            assert name not in sources
            data = archive.read(p)
            assert data==(ROOT/prefix/name).read_bytes()
            (folder/name).write_bytes(data)
            sources[name]=sha256(data).hexdigest()
        assert len(sources)==8

        def execute(script,*args):
            out = subprocess.run([sys.executable,'-B','-X','utf8',prefix+'/'+script,*args],
                                 cwd=tmp,capture_output=True,check=True,timeout=60)
            return (out.stdout+out.stderr).decode()
        a = json.loads(execute('text_tokenization.py'))
        b = json.loads(execute('text_tokenization.py','--output','labs/runs/tokenization-first'))
        log = execute('check_examples.py')
        assert a==b and all(r['roundtrip'] for r in a['records'])
        assert log.rstrip().endswith('OK')
        count = int(re.search(r'Ran (\d+) tests',log)[1])
        files = [k for k in dep['inputs'] if k.endswith('/tokenizer.json')]
        old = json.loads(execute('roundtrip.py'))
        for file in files:
            p = S/'datawhalechina/diy-llm/coursework'/file
            assert digest(p)==dep['inputs'][file]['sha256']
            live = json.loads(execute('roundtrip.py','--tokenizer',p))
            assert live['upstream_source']=='checked_local_file' and live['cases']==old['cases']
        assert len(files)==3

        spec = spec_from_file_location('reader_example',folder/'text_tokenization.py')
        lab = module_from_spec(spec)
        spec.loader.exec_module(lab)
        codec = lab.ByteBPE.from_dict(read(Path(tmp)/'labs/runs/tokenization-first/tokenizer.json'))
        distinct = set()
        sizes = Counter()
        for cp in range(0x4e00,0xa000):
            s = chr(cp)
            ids = codec.encode(s)
            assert codec.decode(ids)==s and codec.decode_bytes(ids)==s.encode()
            tagged = codec.encode(s,add_eos=True)
            assert codec.decode(tagged,strip_final_eos=True)==s
            distinct.add(tuple(ids))
            sizes[len(ids)]+=1
        assert len(distinct)==dep['tokenizer']['tested']==20992
        other = dep['tokenizer']['samples']
        assert other['岗']==other['弼'] and codec.encode('岗')!=codec.encode('弼')
        assert other['é']==other['e\u0301'] and codec.encode('é')!=codec.encode('e\u0301')
        return dict(package=digest(full),sources=sources,tests=count,samples=len(old['cases']),
                    upstream_files=len(files),distinct=len(distinct),sizes=sizes,
                    example={s:codec.encode(s) for s in ('岗','弼','甲','相机','é','e\u0301')},
                    python=sys.version.split()[0],prior=digest(PREVIOUS))


if __name__=='__main__':
    assert __debug__
    result = dict(script=digest(Path(__file__)),discovery=discovery(),reader=run(Path(sys.argv[1])))
    write(HERE/(Path(__file__).stem+'.json'),result)
    print(result['reader']['tests'],result['reader']['samples'],result['reader']['sizes'],result['reader']['example'])
