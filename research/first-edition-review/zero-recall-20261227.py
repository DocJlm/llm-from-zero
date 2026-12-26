"""Lab92: replay the real reader commands and derive the four-query teaching example."""
from fractions import Fraction
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import platform
import re
import subprocess
import sys
from relocation_inputs import HERE,ROOT,PUBLIC,DIGEST,checksum,save

ZIP='labs/application-retrieval/application-retrieval.zip'
PIN='9c094bd01af379a523b7e23a9dbd136a6abdea24ca239ad443980427149f5300'
BASE=Path('labs/92-rag-evaluation')
REF=BASE/'results/reference-v1'
NEW=BASE/'results/my-run'
UI=ROOT/'docs/.vitepress/theme/data/recall-denominator.json'
CHAPTER=ROOT/'docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md'
PROGRAM=Path(__file__).resolve()


def read(p):
    return json.loads(p.read_bytes())


def digest(b):
    return sha256(b).hexdigest()


def canonical(obj):
    return digest(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())


def delta(a,b,path=""):
 if type(a)!=type(b):yield path
 elif a==b:return
 elif type(a)==dict:
  assert set(a)==set(b)
  for k in a:yield from delta(a[k],b[k],path+'/'+k)
 elif type(a)==list:
  assert len(a)==len(b)
  for i,(x,y) in enumerate(zip(a,b,strict=True)):yield from delta(x,y,path+'/'+str(i))
 else:yield path


def extract(root):
    assert DIGEST[ZIP]==checksum(PUBLIC/ZIP)==PIN
    identities={}
    with ZipFile(PUBLIC/ZIP) as z:
        assert len(z.infolist())==1236
        for f in z.infolist():
            name=f.filename
            p=PurePosixPath(name)
            assert p.as_posix()==name and p.parts[0]=='application-retrieval' and '..' not in p.parts
            assert not f.is_dir() and (f.external_attr>>28)!=10 and ':' not in name and '\\' not in name
            rel=p.relative_to('application-retrieval')
            assert rel.as_posix().casefold() not in identities
            b=z.read(f)
            identities[rel.as_posix().casefold()]=digest(b)
            out=root/rel
            out.parent.mkdir(parents=True,exist_ok=True)
            with out.open('xb') as target:target.write(b)
    for f in ('evaluate.py','test_evaluate.py','metric-cases.json'):
        assert (root/BASE/f).read_bytes()==(ROOT/BASE/f).read_bytes()
    return identities


def compare(old,new,expected):
    diff=list(delta(old,new))
    assert set(diff)==set(expected),(len(diff),diff[:8])
    return diff


def verified(base,row):
    path=(base/row['path']).resolve()
    assert path.is_relative_to(base.resolve())
    assert path.stat().st_size==row['bytes'] and checksum(path)==row['sha256']
    return path


def lineage(base):
    report=read(base/REF/'report.json')
    for group in ('input_file_hashes','source_file_hashes','artifacts'):
        for item in report[group]:verified(base,item)
    binding=verified(base,report['input_file_hashes'][12])
    copy=verified(base,report['artifacts'][13])
    assert binding.read_bytes()==copy.read_bytes()
    source=verified(base,report['source_file_hashes'][65])
    assert verified(base,read(binding)['files'][65])==source
    leaf=verified(source.parent,read(source)['artifacts'][69])
    assert leaf.name=='invalid-checks.json'
    return report,binding,source,leaf


def compare_archive(root):
    a,b,c,d=lineage(ROOT)
    x,y,z,w=lineage(root)
    main=compare(a,x,['/input_file_hashes/12/sha256','/source_file_hashes/65/sha256','/artifacts/13/sha256'])
    labels=compare(read(b),read(y),['/files/65/sha256'])
    source=compare(read(c),read(z),['/artifacts/69/sha256'])
    actual=compare(read(d),read(w),['/10/detail'])
    change=[v for u,v in zip(d.read_bytes(),w.read_bytes(),strict=True) if u!=v]
    assert change==[95]*3
    return dict(report=main,bindings=labels,upstream=source,leaf=actual,underscores=len(change),
                byteLengthsEqual=True,recorded=[dict(path=one.relative_to(ROOT).as_posix(),
                project=checksum(one),download=checksum(two)) for one,two in
                [(REF_PROJECT,root/REF/'report.json'),(b,y),(c,z),(d,w)]])


REF_PROJECT=ROOT/REF/'report.json'


def exercise(root):
    text=CHAPTER.read_text('utf8')
    commands=['python -X utf8 -B -m unittest discover -s labs/92-rag-evaluation -p test_evaluate.py -v',
              'python -X utf8 -B labs/92-rag-evaluation/evaluate.py --output results/my-run']
    assert all(cmd+'\n' in text and cmd in (root/BASE/'README.md').read_text('utf8') for cmd in commands)
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONHOME','PYTHONPATH','PYTHONOPTIMIZE')}
    def invoke(cmd,exit_code=0):
        result=subprocess.run([sys.executable,*cmd.split()[1:]],cwd=root,env=env,capture_output=True,
                              encoding='utf8',timeout=90)
        assert result.returncode==exit_code,(result.returncode,result.stderr[-800:])
        return result
    tests=invoke(commands[0])
    assert 'Ran 8 tests' in tests.stderr and tests.stderr.rstrip().endswith('OK')
    done=json.loads(invoke(commands[1]).stdout)
    assert not done['model_execution'] and done['invalid_checks']==24
    report=root/NEW/'report.json'
    identity=checksum(report)
    refused=json.loads(invoke(commands[1],2).stderr)
    assert refused['code']=='invalid_output_directory' and identity==checksum(report)
    old=read(root/REF/'report.json')
    fresh=read(report)
    assert fresh['all_invalid_checks_passed'] and all(row['passed'] for row in fresh['invalid_inputs'])
    assert len(fresh['input_file_hashes'])==13 and len(fresh['source_file_hashes'])==68
    for flag in ['model_execution','tokenizer_execution','automatic_judge']:assert fresh[flag] is False
    for group in ('input_file_hashes','source_file_hashes','artifacts'):
        for row in fresh[group]:verified(root,row)
    assert len(fresh['artifacts'])==14
    assert list(delta(old,fresh))==[f'/artifacts/{i}/path' for i in range(14)]
    for original,item in zip(old['artifacts'],fresh['artifacts'],strict=True):
        assert Path(item['path']).relative_to(NEW)==Path(original['path']).relative_to(REF)
    return fresh,dict(commands=commands,tests=8,invalid=24,originalInputs=13,linkedSources=68,
                      differingArtifactPaths=14,refusedReuse=refused['code'],report=identity)


def count(rows,ids,mode):
    chosen=[]
    for row in rows:
        if row['id'] not in ids:continue
        field=row['score']
        if mode=='truth' and not field:continue
        if mode=='defined' and field is None:continue
        if mode=='text' and not row['text']:continue
        chosen.append((row['id'],Fraction(row['hits'],row['total']) if row['total'] else Fraction(0)))
    mean=sum((v for k,v in chosen),Fraction())/len(chosen) if chosen else None
    return dict(included=[k for k,v in chosen],mean=str(mean) if mean is not None else None)


def derive(root,report):
    inputs=read(root/BASE/'metric-cases.json')
    cases={c['case_id']:c for c in inputs['cases']}
    by_id={c['case_id']:c for c in report['math_cases']}
    assert len(cases)==len(by_id)==10 and by_id['H05']['results'] is None
    assert all(r['k']!=3 for r in by_id['H10']['results'])
    agg=report['math_aggregation']
    assert agg['members']==['H01','H02'] and agg['k']==3 and agg['macro_recall']['fraction']=='5/6'
    rows=[]
    for key in ['H01','H02','H03','H04']:
        case=cases[key]
        assert by_id[key]['status']=='scored' and 3 in case['cutoffs']
        r,=[s for s in by_id[key]['results'] if s['k']==3]
        positives={k for k,v in case['grades'].items() if v>=1}
        hits=len(set(case['ranking'][:3]) & positives)
        total=len(positives)
        assert r['ranking_prefix']==case['ranking'][:3]
        assert (hits,total)==(r['hits'],r['relevant_total'])
        score=r['recall']
        assert (score['numerator'],score['denominator'])==(hits,total)
        assert score['fraction']==(str(Fraction(hits,total)) if total else None)
        assert score['float']==(hits/total if total else None)
        assert score['null_reason']==('zero_relevant_items' if not total else None)
        rows.append(dict(id=key,hits=hits,total=total,score=score['float'],text=score['fraction']))
    assert rows[-1]['score']==0 and rows[-1]['text']=='0'
    outputs=[]
    for bits in range(16):
        ids=[r['id'] for i,r in enumerate(rows) if bits & (1<<i)]
        for policy in ['defined','truth','zero','text']:
            outputs.append(dict(mask=bits,policy=policy,**count(rows,ids,policy)))
    assert [x['mean'] for x in outputs if x['mask']==15]==['5/9','5/6','5/12','5/9']
    assert outputs[12]['mean']=='5/6'
    save(UI,dict(zip=PIN,source=checksum(root/BASE/'metric-cases.json'),rows=rows))
    return dict(ui=checksum(UI),mathCases=canonical(report['math_cases']),expected=outputs)


def main(parent):
    with TemporaryDirectory(dir=parent,prefix='四题 92 ') as name:
        root=Path(name)
        loaded=extract(root)
        history=compare_archive(root)
        fresh,replay=exercise(root)
        evidence=derive(root,fresh)
        after={p.relative_to(root).as_posix().casefold():checksum(p) for p in root.rglob('*') if p.is_file()}
        assert all(after[k]==v for k,v in loaded.items()) and len(after)==len(loaded)+15
    assert not root.exists() and checksum(PUBLIC/ZIP)==PIN
    print(replay, len(evidence['expected']))
    save(PROGRAM.with_suffix('.json'),dict(program=checksum(PROGRAM),archive=ZIP,sha256=PIN,
         members=len(loaded),python=platform.python_version(),lineage=history,replay=replay,example=evidence))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main(Path(sys.argv[1]).resolve(strict=True))
