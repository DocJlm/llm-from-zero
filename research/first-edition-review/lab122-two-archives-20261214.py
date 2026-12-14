"""Exercise the two released-input identities, the isolated reader check and malformed controls."""
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse
import json
import os
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

rev = import_module('lab122-reader-revision-20261214')
LAB = Path('labs/122-capability-project')
PREFIX = 'research/first-edition-review/part17-lab122-'
PAIRS = PREFIX+'pairs.json'
BUNDLE = PREFIX+'bundle.json'
MAIN = ROOT/rev.MAIN
SUPPLEMENT = ROOT/'docs/public/labs/answer-pairs/answer-pairs.zip'


def materialize(raw, root):
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        assert len(set(names)) == len(names)
        for name in names:
            dest = (root/name).resolve()
            assert dest.is_relative_to(root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as f:
                f.write(z.read(name))
    return names


def cpu(root, python):
    names = materialize(MAIN.read_bytes(),root)
    old = rev.earlier(rev.MAIN)
    assert rev.sha(old) == rev.LEGACY
    revision = read(HERE/'lab122-reader-revision-20261214.json')
    assert digest(MAIN) == revision['archive']
    with ZipFile(BytesIO(old)) as z:
        assert z.namelist() == names
        loaded = {n:(root/n).read_bytes() for n in names}
        assert sorted(k for k in names if loaded[k] != z.read(k)) == revision['changed']
    meta = rev.verify(loaded)
    assert meta['reader_revision']['original_sha256'] == rev.LEGACY
    script = LAB/'reader_check_v1.py'
    assert digest(root/script) == digest(ROOT/script)
    env = {k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
    env.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    check = ('import torch,sys,json; print(json.dumps([sys.version.split()[0],torch.__version__]))')
    versions = json.loads(subprocess.check_output([python,'-E','-B','-c',check],cwd=root,env=env,timeout=100))
    assert versions[1].endswith('+cpu')
    folder = LAB/'results/my-reader-check'
    args = [python,'-B','-E','-X','utf8',script,'--output',folder]
    p = subprocess.run(args,cwd=root,env=env,capture_output=True,timeout=150)
    if p.returncode:
        print('CPU readback failed',p.returncode,flush=True)
        (root/'reader-error.log').write_bytes(p.stderr)
        raise RuntimeError('CPU replay')
    report = read(root/folder/'report.json')
    assert report == json.loads(p.stdout) and report['passed']
    assert report['optimizer_updates'] == 0 and not report['public_model_execution']
    assert report['generated_attempts'] == 16 and len(report['results']) == 2
    assert report['source_sha256'] == digest(ROOT/script)
    for name in ('base','lora-17081'):
        rows = read(root/folder/(name+'.json'))
        saved = (root/LAB/'results/generation-stage-v1/scored'/name/'cpu-old-train.jsonl').read_bytes().splitlines()
        assert len(rows) == report['results'][name]['rows'] == 8
        for a,b in zip(rows, map(json.loads,saved[:8]), strict=True):
            assert a['id'] == b['id'] and a['sampled_ids'] == b['sampled_ids'] and a['score'] == b['score']
    return dict(runtime=versions, result=report)


def verify(dest):
    proof = read(HERE/'lab122-reader-revision-20261214.json')
    cpu_result = read(dest/'cpu.json')
    extracted = dest/'reader'
    with ZipFile(MAIN) as z:
        assert all(z.read(k) == (extracted/k).read_bytes() for k in z.namelist())
    assert read(extracted/LAB/'results/my-reader-check/report.json') == cpu_result['result']
    assert cpu_result['result']['passed'] and proof['script'] == digest(Path(rev.__file__))
    assert digest(MAIN) == proof['archive']
    with TemporaryDirectory(dir=dest) as tmp:
        assert rev.package(Path(tmp)) == proof
    old, current = rev.earlier(rev.MAIN), MAIN.read_bytes()
    original = json.loads(rev.earlier(PAIRS))
    cases = read(ROOT/PAIRS)
    assert len(original['cases']) == len(cases['cases']) == 36
    assert original['controls'] == cases['controls'] and len(cases['controls']) == 6
    for a,b in zip(original['cases'],cases['cases'],strict=True):
        assert a['archive'] == rev.LEGACY and b == dict(a,archive=proof['archive'])
    bundle = read(ROOT/BUNDLE)
    assert digest(SUPPLEMENT) == bundle['sha256']
    with TemporaryDirectory(dir=dest) as tmp:
        folder = Path(tmp)
        members = materialize(SUPPLEMENT.read_bytes(),folder)
        home = folder/'answer-pairs'
        assert len(members) == len(bundle['members']) == 6
        for k,h in bundle['members'].items():
            assert digest(home/k) == h
            if k != 'START.txt':
                assert h == digest(ROOT/k)
        command = [sys.executable,'-I','-B','-S','-X','utf8',LAB/'pair_answers.py',MAIN.name]
        driver = home/MAIN.name
        assert rev.LEGACY in (home/'START.txt').read_text(encoding='utf8')
        assert proof['archive'] in (home/'START.txt').read_text(encoding='utf8')
        pairs = 0
        for payload, expected in [(old,original),(current,cases)]:
            driver.write_bytes(payload)
            for case in expected['cases']:
                args = ['--model',case['model'],'--split',case['split'],'--task',case['task']]
                res = subprocess.run(command+args,cwd=home,capture_output=True,timeout=20)
                assert res.returncode == 0 and not res.stderr and json.loads(res.stdout) == case
                pairs += 1
            assert rev.sha(payload) == digest(driver)
        bad = dict(truncated=current[:-1], appended=current+b'changed',
                   byte_changed=current[:9]+bytes([current[9]^1])+current[10:],
                   companion=SUPPLEMENT.read_bytes())
        for key,raw in bad.items():
            driver.write_bytes(raw)
            proc = subprocess.run(command,cwd=home,capture_output=True,timeout=20)
            assert proc.returncode != 0 and not proc.stdout
            assert 'Lab 122 V2 主包校验失败'.encode() in proc.stderr
    public = ROOT/'docs/public'
    chart = public/'labs/archive-checksums.txt'
    checksums = {p:h for h,p in (s.split('  ') for s in chart.read_text().splitlines())}
    prior = {p:h for h,p in (s.split('  ') for s in rev.earlier('docs/public/labs/archive-checksums.txt').decode().splitlines())}
    assert len(checksums) == len(prior) == 198 and prior.keys() == checksums.keys()
    updated = {p for p in prior if prior[p] != checksums[p]}
    assert updated == {obj.relative_to(public).as_posix() for obj in (MAIN,SUPPLEMENT)}
    notices = public/'notices/experiment-packages.txt'
    for name in (MAIN,SUPPLEMENT):
        assert digest(name) == checksums[name.relative_to(public).as_posix()]
        assert digest(name) in notices.read_text(encoding='utf-8-sig')
        lines = (name.parent/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines()
        assert digest(name)+'  '+name.name in lines
        for line in lines:
            h,relative = line.split('  ')
            assert digest(name.parent/relative) == h
    urls = read(ROOT/'scripts/pages-downloads.json')
    prior_urls = json.loads(rev.earlier('scripts/pages-downloads.json'))
    assert prior_urls['history'] == urls['history']
    delta = [b for a,b in zip(prior_urls['release'],urls['release'],strict=True) if a != b]
    assert delta == [dict(path=MAIN.relative_to(public).as_posix(),bytes=len(current),sha256=rev.sha(current))]
    result = dict(revision=rev.REV,script=digest(Path(__file__)),receipt=digest(HERE/'lab122-reader-revision-20261214.json'),
                  cpu=cpu_result, originals=rev.LEGACY,reader=digest(MAIN),supplement=digest(SUPPLEMENT),
                  previous_cases=rev.sha(rev.earlier(PAIRS)),cases=digest(ROOT/PAIRS),
                  exact_commands=pairs,refused=list(bad),semantic_checks=list(cases['controls']),
                  release_metadata=digest(ROOT/'scripts/pages-downloads.json'),notices=digest(notices),
                  current_checksums=digest(chart),changed_reader_paths=sorted(updated),uploaded=False)
    write(dest/'verified.json',result)
    print('CLI comparisons',pairs,'refusals',list(bad),'changed paths',sorted(updated))


def cli():
    if not __debug__:
        raise RuntimeError('Assertions required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--python',type=Path)
    p.add_argument('--cpu-only',action='store_true')
    p.add_argument('--checked-cpu',action='store_true')
    args = p.parse_args()
    dest = args.folder.resolve()
    assert not dest.is_relative_to(ROOT)
    dest.mkdir(parents=True,exist_ok=True)
    if not args.checked_cpu:
        root = dest/'reader'
        root.mkdir()
        result = cpu(root,args.python.resolve())
        write(dest/'cpu.json',result)
        print('Verified CPU responses',result['result']['generated_attempts'],flush=True)
    if not args.cpu_only:
        verify(dest)


if __name__ == '__main__':
    cli()
