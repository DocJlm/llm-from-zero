"""Lab120 archive replay, completeness counterexamples and a discrete-time oracle."""
from collections import Counter
import copy
from itertools import permutations
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

LAB=Path('labs/120-research-records')
PUBLIC=ROOT/'docs/public'/LAB
SPEC=LAB/'record-spec-v1.json'
RESOURCES=LAB/'author-resources-v1.json'
PROGRAM=LAB/'record_packet_v1.py'
SUPPLEMENT=LAB/'vary_release.py'
CHECK=LAB/'check_packet.py'
CLI=[sys.executable,'-B','-I','-S','-X','utf8']
EXPECTED={'archived-evidence/interpret_v1.py','archived-evidence/normal-scenarios-v1.json',
          'archived-evidence/report.json','author-resources.json','record-spec.json','record_packet_v1.py',
          'resource-summary.json','inspection.json'}


def extract(root):
    for line in (PUBLIC/'SHA256SUMS.txt').read_text().splitlines():
        h,name=line.split()
        assert Path(name).name==name and digest(PUBLIC/name)==h
    path=PUBLIC/'research-records-v1.zip'
    with ZipFile(path) as z:
        assert len(z.namelist())==len(set(z.namelist()))==26 and z.testzip() is None
        for name in z.namelist():
            f=(root/name).resolve()
            assert f.is_relative_to(root)
            raw=z.read(name)
            if name not in ('START.txt','SOURCES.txt'):
                assert raw==(ROOT/name).read_bytes(),name
            f.parent.mkdir(parents=True,exist_ok=True)
            with f.open('xb') as stream:
                stream.write(raw)
    run=subprocess.run([sys.executable,'-B','-S','-X','utf8','-m','unittest','-v','test_record_packet_v1.py'],
                       cwd=root/LAB,capture_output=True,timeout=30,check=True)
    names=[s.split()[0] for s in run.stderr.decode().splitlines() if s.endswith(' ... ok')]
    assert len(names)==10 and run.stderr.strip().endswith(b'OK')
    return dict(sha256=digest(path),members=26,tests=names)


def lineage(root):
    spec=read(root/SPEC)
    old=ROOT/'docs/public/labs/119-failure-evidence/failure-evidence-v1.zip'
    comparison=read(HERE/'part17-lab119-precision.json')
    assert digest(old)==comparison['original']['archive']
    links={}
    with ZipFile(old) as z:
        for row in spec['artifacts']:
            copy_path=root/LAB/row['path']
            original=ROOT/row['original_project_path']
            assert digest(copy_path)==row['sha256'] and copy_path.stat().st_size==row['bytes']
            assert copy_path.read_bytes()==original.read_bytes()==z.read(row['original_project_path'])
            links[row['id']]=digest(copy_path)
    prior=read(root/LAB/'archived-evidence/report.json')
    assert prior['sources']==dict(input_sha256=links['input'],script_sha256=links['program'])
    assert comparison['entry']!=links['program']
    assert comparison['runs']['original']['numerical_report_unchanged']
    return dict(original_bytes=links,lab119_archive=digest(old),v2_entry_is_distinct=True,
                default_v2_report_matches_bytes_here=links['result']==comparison['runs']['original']['report_sha256'],
                no_historical_calculation_rerun_in_this_check=True)


def packet(root):
    def run(cmd,ok=True,message=None):
        r=subprocess.run(CLI+[PROGRAM,*cmd],cwd=root,capture_output=True,timeout=30)
        if ok:
            assert r.returncode==0,r.stderr
            return json.loads(r.stdout)
        assert r.returncode!=0 and message.encode() in r.stderr,r.stderr
        return message
    target=root/'fresh'
    args=['build','--spec',SPEC,'--resources',RESOURCES,'--output',target]
    built=run(args)
    anchor=built['manifest_sha256']
    assert digest(target/'manifest.json')==anchor
    assert not built['external_anchor_supplied'] and built['files_checked']==8
    reference=read(root/LAB/'results/reference-v2/report.json')['manifest_sha256_retained_before_tamper']
    before={n:digest(target/n) for n in EXPECTED}
    run(args,False,'output already exists')
    outcomes=[]
    (root/CHECK).write_bytes((ROOT/CHECK).read_bytes())
    for variant in ('unaltered','content_only','content_and_updated_hash','omitted_file_and_entry','substitute_name'):
        dest=root/variant
        dest.mkdir()
        for n in EXPECTED|{'manifest.json'}:
            f=dest/n
            if n=='resource-summary.json':
                if variant=='omitted_file_and_entry':
                    continue
                if variant=='substitute_name':
                    f=dest/'another-summary.json'
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes((target/n).read_bytes())
        m=dest/'manifest.json'
        manifest=read(m)
        if variant.startswith('content'):
            f=dest/'inspection.json'
            raw=f.read_bytes()
            assert raw.endswith(b'\n')
            f.write_bytes(raw[:-1]+b' ')
            assert read(f)==read(target/'inspection.json') and digest(f)!=before['inspection.json']
            if variant=='content_and_updated_hash':
                item,=[i for i in manifest['files'] if i['path']=='inspection.json']
                item['sha256']=digest(f)
                write(m,manifest)
        if variant=='omitted_file_and_entry':
            manifest['files']=[row for row in manifest['files'] if row['path']!='resource-summary.json']
            write(m,manifest)
        if variant=='substitute_name':
            item,=[i for i in manifest['files'] if i['path']=='resource-summary.json']
            item['path']='another-summary.json'
            write(m,manifest)
        internal=variant!='content_only'
        anchored=variant=='unaltered'
        cmd=['verify','--packet',dest]
        a=run(cmd,internal,'packet bytes mismatch')
        b=run(cmd+['--expected-manifest-sha256',anchor],anchored,
              'packet bytes mismatch' if variant=='content_only' else 'external manifest anchor mismatch')
        actual={p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()}
        if internal:
            assert a['files_checked']==len(actual)-1 and not a['external_anchor_supplied']
        if anchored:
            assert b['external_anchor_supplied'] and b['manifest_sha256']==anchor
        layout_ok=variant not in ('omitted_file_and_entry','substitute_name')
        assert (actual==EXPECTED|{'manifest.json'})==layout_ok
        extra=subprocess.run(CLI+[CHECK,'--packet',dest,'--expected-manifest-sha256',anchor],
                             cwd=root,capture_output=True,timeout=20)
        assert extra.returncode==int(not anchored),extra.stderr
        check=json.loads(extra.stdout)
        assert check['internal_consistency']==internal and check['accepted']==anchored
        assert check['exact_file_set']==layout_ok and check['missing']==sorted(EXPECTED-actual)
        assert check['extra']==sorted(actual-(EXPECTED|{'manifest.json'}))
        assert check['manifest_matches_saved']==(variant in ('unaltered','content_only'))
        assert check['manifest_sha256']==digest(m)
        outcomes.append(dict(variant=variant,manifest=digest(m),internal=internal,prior_anchor=anchored,scope_check=check,
                             missing_required=sorted(EXPECTED-actual),internal_result=a,anchored_result=b))
    bad=subprocess.run(CLI+[CHECK,'--packet',target,'--expected-manifest-sha256','short'],cwd=root,
                       capture_output=True,timeout=20)
    assert bad.returncode==2 and b'64-character' in bad.stderr
    assert digest(target/'manifest.json')==anchor and all(digest(target/n)==h for n,h in before.items())
    return dict(first_build_anchor=anchor,reference_anchor=reference,matches_historical=reference==anchor,
                overwrite_refused=True,untouched=True,checks=outcomes)


def timeline(root):
    material=read(root/RESOURCES)
    compute=runpy.run_path(str(root/PROGRAM))['resource_summary']
    original=compute(material)
    assert original==read(root/LAB/'results/reference-v2/packet/resource-summary.json')
    def ordered(result):
        return {**result,'segments':sorted(result['segments'],key=lambda r:r['id'])}
    baseline=ordered(original)
    n=0
    for order in permutations(material['segments']):
        assert ordered(compute(dict(material,segments=list(order))))==baseline
        n+=1
    assert n==5040
    (root/SUPPLEMENT).write_bytes((ROOT/SUPPLEMENT).read_bytes())
    compare=runpy.run_path(str(root/SUPPLEMENT))['compare']
    examples=[]
    for t in range(150,181):
        record=compare(t)
        # Independent time slices. Include a second once for each live segment, then take the union.
        active=Counter()
        by_class=Counter()
        for row in material['segments']:
            if row['status']=='planned':
                continue
            end=t if row['id']=='c-allocation' else row['end']
            for second in range(row['start'],end):
                active[second]+=1
                by_class[row['device_class']]+=row['devices']
        assert by_class=={'GPU-A':480+2*(t-150),'GPU-B':60,'CPU-slot':80}
        assert len(active)==240+max(0,t-160) and sum(active.values())==350+(t-150)
        for name,complete in [('last_observation',False),('release_confirmed',True)]:
            answer=record[name]
            assert answer['gpu_a']==dict(known_device_seconds=by_class['GPU-A'],complete_for_observed_segments=complete)
            assert answer['envelope_seconds']==max(active)-min(active)+1==260
            assert answer['sum_seconds']==sum(active.values()) and answer['union_seconds']==len(active)
            assert answer['uncovered_seconds']==260-len(active)
            assert set(active)=={s for a,b in answer['intervals'] for s in range(a,b)}
            assert answer['planned']==['planned-allocation']
            assert answer['unknown_ends']==([] if complete else ['c-allocation'])
            assert answer['observed_allocations_complete']==complete
            assert (answer['end'],answer['last_observed'])==((t,None) if complete else (None,t))
        if t in (150,160,170,180):
            replay=json.loads(subprocess.check_output(CLI+[SUPPLEMENT,'--second',str(t)],cwd=root,timeout=20))
            assert replay==record
            examples.append(record)
    for complete in (False,True):
        data=copy.deepcopy(material)
        row,=[r for r in data['segments'] if r['id']=='c-allocation']
        if complete:
            row.update(status='failed',end=181,last_observed=None)
        else:
            row['last_observed']=181
        try:
            compute(data)
        except ValueError as err:
            assert str(err)=='resume precedes prior observation'
        else:
            raise AssertionError('unexpected acceptance of a boundary past the modeled resume')
    for value in ('149','181','150.5'):
        rejected=subprocess.run(CLI+[SUPPLEMENT,'--second',value],cwd=root,capture_output=True,timeout=15)
        assert rejected.returncode!=0
    assert digest(root/RESOURCES)==digest(ROOT/RESOURCES)
    return dict(permutations=n,checked_hypotheses=62,post_resume_refusals=2,invalid_cli=3,examples=examples,
                scope='discrete authored allocation intervals only; no measured device use, cost or training')


if __name__=='__main__':
    assert __debug__
    with TemporaryDirectory(prefix='records-') as tmp:
        root=Path(tmp).resolve()
        record=dict(script=digest(Path(__file__)),plan=digest(HERE/'part17-lab120-plan.md'),
                    supplement=digest(ROOT/SUPPLEMENT),scope_check=digest(ROOT/CHECK),archive=extract(root),links=lineage(root),
                    packet=packet(root),timeline=timeline(root))
        write(HERE/'part17-lab120-audit.json',record)
        print(record['links'])
        print([(row['variant'],row['internal'],row['prior_anchor'],row['missing_required']) for row in record['packet']['checks']])
        print(record['timeline']['permutations'],record['timeline']['checked_hypotheses'])
