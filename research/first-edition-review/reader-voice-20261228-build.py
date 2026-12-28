"""Build and loopback-test one isolated candidate. Never deploy. Keep immutable phase receipts."""
from importlib import import_module
from pathlib import Path
import shutil
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
receiver=import_module('reader-voice-20261228-copy')
selector=import_module('reader-voice-20261228-checkout')
project=receiver.project
b=project.b
prev=b.prev
py=[sys.executable,'-B','-X','utf8']


def main(logs,lint):
    root,header=receiver.locate(logs)
    evidence=read(logs/'projection.json')
    assert digest(lint)==b.step.ship.LINTER_SHA and evidence['driver']==digest(Path(project.__file__))
    assert evidence['owner']==header['owner']
    tip=evidence['projection']['source']
    assert evidence['projection']['strict'] and header['private']==project.PIN
    assert not (logs/'build.json').exists() and shutil.disk_usage(logs).free>4_000_000_000
    prev.verify(root,tip)
    tasks={}
    def run(name,args,extra=None):
        saved=logs/(name+'-success.json')
        if not saved.exists():
            path=logs/(name+'.log')
            if path.exists():
                failed=logs/(name+'-attempt-'+digest(path)[:16]+'.log')
                if failed.exists():raise ValueError('repeated failure '+name)
                path.rename(failed)
            value=prev.command(root,logs,name,args,extra)
            write(saved,dict(commit=tip,**value))
        result=read(saved)
        assert result.pop('commit')==tip and result['log']==digest(logs/(name+'.log')) and result['exit']==0
        tasks[name]=result

    npm=shutil.which('npm.cmd')
    assert npm
    run('install',[npm,'ci','--offline','--ignore-scripts','--no-audit','--no-fund','--registry=https://registry.npmjs.org'])
    lock=read(root/'package-lock.json')['packages']
    installed=read(root/'node_modules/.package-lock.json')['packages']
    assert digest(root/'package-lock.json')==b.base.prior['build']['runs']['install']['lock']
    assert len(installed)==249
    assert all((obj['version'],obj['integrity'])==(lock[k]['version'],lock[k]['integrity']) for k,obj in installed.items())
    run('catalog',['node','scripts/build-catalog.mjs'])
    prev.verify(root,tip)
    assert evidence['checkout']==digest(Path(selector.__file__)) and evidence['projection']['independent']
    assert evidence['transfer']==digest(Path(receiver.__file__))
    assert (root/project.p.MANIFEST).read_bytes()==project.p.next_manifest(project.locate(logs)[0])
    run('tests',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
    text=(logs/'tests.log').read_text('utf8').splitlines()
    assert all('# '+k in text for k in ['tests 872','pass 872','fail 0','cancelled 0','skipped 0','todo 0'])
    passes=['all revised sidecars and the two warehouse download tables identify their own bytes',
            'the four rows match the current archive, Lab92 inputs and original two-member exercise',
            'Lab95 in the manual and the exercise introduction point to the same heading',
            'both previous application ZIPs resolve to the right replacement, not its contents']
    passes.extend(['every cited model report has a source for the revision observed during review',
        'the scalar example follows the v2 forward step, including the sign of the empty condition',
        'all nine positions in each of the three examples agree with the independent closed forms',
        'no movement beyond the eight steps or between presets',
        'a sparse tree or a same-named ZIP in another directory cannot remove a declared download',
        'the reader list distinguishes equal filenames by path and hashes the current bytes',
        'the Lab86 single step still explains why the version check was skipped'])
    passes.extend(['Lab106 records preserve all successful requests and never group missing output as a file',
        'One E05 WAV has six requests but the FLAC represents just one of them',
        'Equal duration, text and even thread count do not identify the signal',
        'Lab106 rejects a missing WAV digest, reused request, ambiguous group and edited FLAC digest',
        'Two-dimensional router projects to both CPU examples including the dropped mass',
        'K3 inline example separates ordinary text encoding from image placeholders',
        'Mistral date and character offsets remain tied to the explicit system prompt',
        'Only auto_map disappeared from the two compared Molmo3 configurations'])
    passes.extend(['Full text candidates require the exact cited arXiv identifier and version',
        'A journal copy or paired reading must be a unique, usable source of this article',
        'Every extra original comes from the cited sources and remains in the compact reader catalog'])
    passes.extend(['the retrieved version can disappear before a prompt is assembled',
        'a larger input can fit a second extract but cannot recover a retrieval miss',
        'a whole excerpt or nothing is sent, with no cross-request state',
        'every gain and observed KL slider pair agrees with exact twentieths'])
    passes.extend(['both partitions and totals reproduce the printed Phi pass rates',
                   'two group sliders cover all feasible pass/fail tables with no fictitious overlap',
                   'MM-MT-Bench lengths reproduce the recorded data, including absent turns'])
    passes.extend(['Lab106 resumes inside each block and at both ends of the recorded timeline',
                   'local playback requires the selected WAV, even for equal durations',
                   'previous speech downloads point only to the records edition'])
    for name in passes:
        assert len([s for s in text if s.startswith('ok ') and s.endswith(' - '+name)])==1,name
    run('sample-origins',[sys.executable,'-I','-B','-X','utf8','-S','scripts/verify-sample-origins.py'])
    samples=(logs/'sample-origins.log').read_text('utf8')
    assert all(k in samples for k in ('204','195','62','29','94','D03-0011','128','156'))
    run('records-only',py+['research/first-edition-review/voice-distribution-20261228.py'])
    assert read(logs/'records-only.log')['zip']==project.voice.CURRENT
    assert read(logs/'records-only.log')['members']==118
    run('publish',py+['-m','unittest','discover','-s','publishing'])
    text=(logs/'publish.log').read_text('utf8')
    assert 'Ran 28 tests' in text and text.strip().endswith('OK')
    run('records',py+['scripts/verify-records.py'])
    text=(logs/'records.log').read_text('utf8')
    assert tip in text and '4205' in text and '读者副本' in text
    prev.verify(root,tip)
    run('bundle',['node','--max-old-space-size=5760','--max-semi-space-size=8',
                  'scripts/stage-pages.mjs',prev.PREVIEW],
        dict(LLM_BOOK_REVIEW_DIR=str(logs),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
    site,=logs.glob('pages-*')
    manifest=read(site/'manifest.json')
    assert manifest['tag']==prev.PREVIEW and not manifest['uploaded'] and len(manifest['release'])==29
    prev.verify(root,tip)
    package=logs/'package'
    run('prepare',py+['publishing/prepare.py',str(site),'--source',tip,'--out',str(package)])
    proof=read(package/'receipt.json')
    assert proof['commit']==tip and proof['rehearsal'] and not proof['uploaded']
    assert proof['site']['pages']==560 and proof['site']['local']==172 and proof['site']['remote']==29
    assert proof['repository']['routes']>=560 and not proof['repository']['fixed_revisions']
    assert proof['gzip_sha256']==b.stream_digest(package/proof['package'])
    assert proof['manifest_sha256']==digest(site/'manifest.json')
    run('receive',py+['publishing/check_local.py',str(site),str(package),str(lint)])
    result=read(package/'transport.json')
    assert result['prepared']==proof and not result['uploaded']
    assert result['read_back']==proof['tree_deployed'] and result['local_http_responses']==30
    assert result['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes'] and result['tests']==28
    prev.verify(root,tip)
    record=dict(**evidence,source=tip,private=project.PIN,builder=digest(SELF),installed=len(installed),
                actions=tasks,uploaded=False,heapMiB=5760,tests=872,totalTests=872,failedTests=0,rechecked=passes,
                publishing=28,manifest=proof['manifest_sha256'],transport=result)
    write(logs/'finished.json',record)
    (logs/'finished.json').replace(logs/'build.json')
    print('prepared',tip,record['manifest'],flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    b.repo.last.shell()
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
