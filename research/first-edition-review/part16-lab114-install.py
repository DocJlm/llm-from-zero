"""Install the built Lab114 download in a fresh, external Windows environment, then run the reader exercise."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import mkdtemp
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT/'.references/part16-evidence'
SITE = ROOT/'docs/public/labs/114-evidence'
DIST = SITE if '--staged' in sys.argv else ROOT/'docs/.vitepress/dist/labs/114-evidence'
LAB = Path('labs/114-multimodal-evidence')


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def require(test, msg):
    if not test:
        raise ValueError(msg)


def unpack(archive, dest):
    dest.mkdir()
    with ZipFile(archive) as z:
        require(z.testzip() is None, 'damaged archive')
        for item in z.infolist():
            path = (dest/item.filename).resolve()
            require(path.is_relative_to(dest) and not item.is_dir(), 'unexpected path')
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f:
                f.write(z.read(item))


def main():
    require(sys.platform == 'win32' and sys.version_info >= (3,12), 'requires Windows and Python >= 3.12')
    WORK.mkdir(parents=True,exist_ok=True)
    home = Path(mkdtemp(prefix='evidence114-')).resolve()
    require(not home.is_relative_to(ROOT), 'choose a system temporary folder outside this checkout')
    (WORK/'latest.txt').write_text(str(home), encoding='utf8')
    env = {k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}
    env.update(PYTHONUTF8='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
    meta = dict(utc=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                outside_checkout=True, source=DIST.relative_to(ROOT).as_posix(), web_files={}, wheels={}, checks={})
    release = read(HERE/'part16-lab114-release.json')
    require((DIST/'SHA256SUMS.txt').read_bytes() == (SITE/'SHA256SUMS.txt').read_bytes(), 'manifest')
    for line in (SITE/'SHA256SUMS.txt').read_text().splitlines():
        h,n = line.split()
        require(Path(n).name == n and digest(DIST/n) == digest(SITE/n) == h, n)
        meta['web_files'][n] = h
    package, = DIST.glob('llm-evidence-*.zip')
    require(digest(package)==release['download'], 'versioned archive')
    setup, exercise = home/'install', home/'exercise'
    unpack(package, setup)
    unpack(DIST/'version-walkthrough-v2.zip', exercise)
    for row in read(setup/'SHA256SUMS.json')['files']:
        path = setup/row['file']
        require(digest(path)==row['sha256'] and path.stat().st_size==row['bytes'],path.name)
        if path.suffix == '.whl':
            meta['wheels'][path.name] = row['sha256']
    require(len(meta['wheels']) == 2, 'wheel count')
    for name in ['page-summary.png','page-correction.png']:
        require(digest(exercise/LAB/'material-b-v1'/name) == meta['web_files'][name], name)
    require(digest(exercise/LAB/'version_walkthrough_v2.py')==digest(ROOT/LAB/'version_walkthrough_v2.py'), 'source')

    def run(label, argv, cwd=setup):
        proc = subprocess.run(argv, capture_output=True, cwd=cwd, env=env, timeout=360)
        (home/(label+'.out')).write_bytes(proc.stdout)
        (home/(label+'.err')).write_bytes(proc.stderr)
        if proc.returncode:
            print((proc.stdout+proc.stderr).decode('utf-8','replace')[-1000:],flush=True)
            raise RuntimeError(label)
        meta['checks'][label] = proc.returncode
        print(label,'ok',flush=True)
        return proc.stdout

    run('venv',[sys.executable,'-m','venv','.venv-evidence'])
    scripts = setup/'.venv-evidence/Scripts'
    py = scripts/'python.exe'
    run('install',[py,'-m','pip','install','--index-url','https://pypi.org/simple','-c','constraints.txt',
                   '--report',home/'install.json',*sorted(meta['wheels'])])
    meta['installed'] = {item['metadata']['name']:dict(version=item['metadata']['version'],
                         sha256=item['download_info']['archive_info']['hashes']['sha256'])
                         for item in read(home/'install.json')['install']}
    observed = {k.lower().replace('_','-'):v['version'] for k,v in meta['installed'].items()}
    for line in (setup/'constraints.txt').read_text().splitlines():
        if line and not line.startswith('#'):
            package_name, expected = line.split('==')
            require(observed[package_name] == expected, package_name)
    run('pip-check',[py,'-m','pip','check'])
    doctor = json.loads(run('doctor',[scripts/'llm-evidence.exe','doctor']))
    require(doctor['release']['manifest_sha256']==release['package_manifest_sha256'] and
            doctor['release']['version']==release['version'], 'new package identity')
    require(doctor['web_assets']==4 and not doctor['model_loaded'], 'doctor')
    meta['doctor'] = {k:doctor[k] for k in ('legacy_manifest_sha256','web_assets','dependencies','model_loaded')}
    run('isolation',[py,'-I','-c',
        "import sys,importlib.util as u,llm_evidence_assistant as a,llm_study_assistant as b;from pathlib import Path;"
        "assert all(Path(x.__file__).resolve().is_relative_to(Path(sys.prefix)) for x in (a,b));"
        "assert not any(u.find_spec(n) for n in ('torch','whisper','transformers'))"])
    output = exercise/LAB/'results/my-version-walkthrough'
    run('walkthrough',[sys.executable,'-X','utf8',LAB/'version_walkthrough_v2.py',
                       '--python',py,'--output',output], exercise)
    data = read(output/'report.json')
    require(data['passed'] and len(data['commands']) == 26 and len(data['checks']) == 9 and
            all(x['passed'] for x in data['checks']) and not data['model_execution'], 'walkthrough')
    prefix = [str(py),'-I','-X','utf8','-m','llm_evidence_assistant']
    require(all(r['argv'][:len(prefix)]==prefix for r in data['commands']), 'interpreter or module')
    actions = [r['argv'][len(prefix):len(prefix)+2] for r in data['commands']]
    errors = [i for i,c in enumerate(data['commands']) if c['exit_code']]
    require(len(errors)==1 and actions[errors[0]] == ['workspace','save'], 'unexpected failures')
    rejected = read(output/'commands'/('%02d.stdout'%errors[0]))
    require(rejected.get('result',rejected)['code']=='source_stale','old save')
    meta['walkthrough'] = dict(checks=data['checks'], source_sha256=data['source_sha256'],
        commands=[dict(index=i, action=a if a[0]=='workspace' else a[:1], exit_code=r['exit_code'],
                       stdout_sha256=digest(output/'commands'/f'{i:02}.stdout'),
                       stderr_sha256=digest(output/'commands'/f'{i:02}.stderr'))
                  for i,(a,r) in enumerate(zip(actions,data['commands'],strict=True))],
        old_save_refused='source_stale', final_revision=data['final_note_revision'],model_execution=False)
    meta['script_sha256'] = digest(Path(__file__))
    (HERE/'part16-lab114-install.json').write_bytes((json.dumps(meta,indent=2,ensure_ascii=False)+'\n').encode())


if __name__ == '__main__':
    main()
