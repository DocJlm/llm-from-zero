"""Run both Python fence styles of Part V against the reader ZIP. Keep deliberate failures explicit."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import codecs
import json
import math
import re
import subprocess
import sys
import unicodedata

LAB=import_module("part05-goals-20261229-labs")
OLD=import_module('greedy-rounding-20261229')
BASE=LAB.BASE
ROOT=LAB.ROOT
HERE=LAB.HERE
SELF=Path(__file__).resolve()


def replay(folder):
    LAB.BASE.command(['labs/23-language-generation/language_generation.py','--out','labs/runs/generation-first'],folder)
    pages=[]
    for page in sorted((ROOT/'docs/zh-cn/course/05-text-language').glob('*.md')):
        text=page.read_text('utf8')
        number=int(re.search(r'^order: (\d+)$',text,re.M)[1])
        runs=[]
        source=re.findall(r'^(`{3}|~{3})([^\n]*)\n(.*?)^\1[ \t]*$',text,re.M|re.S)
        assert len([1 for _,t,_ in source if t=='python'])==len(re.findall(r'^(?:`{3}|~{3})python$',text,re.M))
        for i,(fence,lang,code) in enumerate(source):
            if lang!='python':
                continue
            key=(number,i)
            if key==(504,3):
                assert 'strict=True' in code and 'short_targets =' in source[2][2]
                code=source[2][2]+'\n'+code
            script=folder/f'{number}-{i}.py'
            script.write_bytes(code.encode())
            p=subprocess.run([sys.executable,'-B','-X','utf8',script.name],cwd=folder,
                             capture_output=True,encoding='utf8',timeout=180)
            if key==(504,3):
                assert p.returncode==1 and 'ValueError: zip() argument 2 is shorter' in p.stderr, p.stderr[-350:]
            else:
                assert p.returncode==0 and not p.stderr,(key,p.stderr[-340:])
            out=p.stdout.strip()
            if key==(501,6):
                assert out.splitlines()==['63 61 66 65 cc 81 -1','63 61 66 c3 a9 3']
            if key==(503,4):
                assert out=='True 16 8\nFalse 16 16'
            if key==(503,5):
                assert out.splitlines()==['False 2.0 2.0 3.0 2.0','1.7 1.8','True 2.0 2.0 5.0 5.0','1.5 1.5']
            if key==(505,3):
                assert out.endswith('0.07 0.072436 0.1 True') and '。' in out and '你' in out, out
                trace=json.loads((folder/'labs/runs/generation-first/report.json').read_bytes())['sampling']['base']['trace']
                assert all(f"{row['uniform_draw']:.6f}" in text for row in trace[:4])
            if key==(506,7):
                assert out.splitlines()==["2 ['学', 'AI'] 2.801909","3 ['AI'] 2.801909"]
            runs.append([i, fence, p.returncode, sha256(out.encode()).hexdigest()])
        pages.append(dict(order=number,runs=runs))
    assert sum(len(row['runs']) for row in pages)==29
    return sorted(pages,key=lambda p:p['order'])


def boundaries(folder):
    bpe=BASE.module(folder/'labs/20-text-tokenization/text_tokenization.py')
    model,_=bpe.train(['AI AI','AI A','我学AI'],2)
    split=model.encode('AI')+model.encode(' AI')
    whole=model.encode('AI AI')
    assert split==[257,32,257] and whole==[258,257]
    assert model.decode(split)==model.decode(whole)=='AI AI'
    alt,history=bpe.train(['bc','bc','ab'],2)
    assert alt.encode('abc')==[97,257] and alt.decode([258,99])=='abc'
    assert [r['pair'] for r in history]==[[98,99],[97,98]]
    _,hist=bpe.train(['aaaa'],1)
    assert [hist[0][key] for key in ('pair_frequency','replacements')]==[3,2]
    raw='我学AI🙂'.encode()
    for i in range(len(raw)+1):
        obj=codecs.getincrementaldecoder('utf8')()
        assert obj.decode(raw[:i],final=False)+obj.decode(raw[i:],final=True)=='我学AI🙂'
    obj=codecs.getincrementaldecoder('utf8')()
    assert obj.decode(raw[:2],final=False)==''
    try:
        obj.decode(b'',final=True)
    except UnicodeDecodeError as e:
        assert e.start==0 and e.end==2
    else:
        raise AssertionError('missing final flush failure')
    return dict(allCuts=len(raw)+1,flushRejected=True,split=split,whole=whole,
                priority=alt.encode('abc'),longest=[258,99])


def score(folder):
    g=BASE.module(folder/'labs/23-language-generation/language_generation.py')
    stored=json.loads((folder/'labs/23-language-generation/validation/default/report.json').read_bytes())
    seq=['我','学','AI','。','你','用','AI','。']
    data=[]
    for s in (1,2,3,4):
        row=g.evaluate_windows(seq,4,s)
        if s!=2:
            assert row==stored['windows'][f'stride_{s}']
        p=[.65,.60,.75,(.9 if s==1 else .4),.03,.25,.75,.4]
        scores={r['position']:r for r in row['rows']}
        expected=[i for i in range(1,9) if s!=4 or i%4]
        assert list(scores)==expected
        total=-math.fsum(math.log(p[i-1]) for i in expected)
        assert math.isclose(total,row['stats']['nll_sum'],rel_tol=1e-14)
        assert math.isclose(math.exp(total/len(expected)),row['stats']['perplexity'],rel_tol=1e-14)
        if len(expected)==8:
            assert row['stats']['utf8_bytes']==22
            assert math.isclose(total/(22*math.log(2)),row['stats']['bits_per_byte'],rel_tol=1e-14)
        else:
            assert 'bits_per_byte' not in row['stats']
        for pos,r in scores.items():
            assert math.isclose(r['nll'],-math.log(p[pos-1]),abs_tol=1e-14)
        data.append(row)
    after=g.decode_distribution(g.model_logits([g.BOS,*seq[:4]]),top_k=1)
    assert math.isclose(after['raw'][5],.03) and after['final'][5]==0
    shots=list(OLD.examples(g))
    prior=json.loads((HERE/'greedy-rounding-20261229.json').read_bytes())
    assert shots==prior['rows'] and OLD.replay(g)==prior['demo']
    assert prior['lab']==sha256((folder/'labs/23-language-generation/language_generation.py').read_bytes()).hexdigest()
    return dict(scenarios=data,filtered=[after['raw'][5],after['final'][5]],rounding=OLD.torch_cpu(shots),
                priorZip=prior['zip'])


def run():
    def inputs():
        paths=[SELF,Path(LAB.__file__),Path(BASE.__file__),Path(OLD.__file__),HERE/'greedy-rounding-20261229.json',
               *sorted((ROOT/'docs/zh-cn/course/05-text-language').glob('*.md'))]
        return {p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths}
    before=inputs()
    with TemporaryDirectory(prefix='text-listings-') as tmp:
        folder=LAB.archive(Path(tmp))
        pages=replay(folder)
        print([(p['order'],len(p['runs'])) for p in pages],flush=True)
        borders=boundaries(folder)
        scores=score(folder)
    assert before==inputs() and not Path(tmp).exists()
    return dict(python=sys.version.split()[0],ucd=unicodedata.unidata_version,inputs=before,package=LAB.PACK['sha256'],
                pages=pages,borders=borders,scoring=scores,released=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    data=run()
    print(data['borders'],data['scoring']['rounding'])
    if '--record' in sys.argv:
        SELF.with_suffix('.json').write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
