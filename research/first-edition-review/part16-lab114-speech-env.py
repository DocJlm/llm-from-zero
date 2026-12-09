"""Create a separate ASR worker environment backed by an existing CPU torch installation."""
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT/'.references/part16-evidence'
LAB = ROOT/'labs/114-multimodal-evidence'
SOURCES = ROOT/'.references/multimodal-audio/whisper/code'
WEIGHT = ROOT/'.references/part16-audio/tiny.pt'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    install = read(HERE/'part16-lab114-install.json')
    home = Path((WORK/'latest.txt').read_text(encoding='utf8'))
    dest = home/'speech'
    dest.mkdir()
    setup = home/'install'
    env = {k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}
    env.update(PYTHONUTF8='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
    lock = read(LAB/'whisper-model-lock-v1.json')
    for item in lock['files']:
        assert digest(SOURCES/item['name']) == item['sha256']
    assert digest(WEIGHT) == lock['weights']['sha256']
    pins = {}
    for row in read(ROOT/'.references/multimodal-asr/runtime-install.json')['install']:
        info = row['metadata']
        pins[info['name']] = dict(version=info['version'],sha256=row['download_info']['archive_info']['hashes']['sha256'])
    for name,item in install['installed'].items():
        if not name.startswith('llm-'):
            pins[name] = item
    for name,h in install['wheels'].items():
        assert digest(setup/name) == h
    deps = dest/'pinned.txt'
    deps.write_text(''.join(f"{name}=={d['version']} --hash=sha256:{d['sha256']}\n"
                            for name,d in pins.items()),encoding='utf8')
    py = dest/'Scripts/python.exe'

    def run(label, args):
        r = subprocess.run(args,cwd=dest,env=env,capture_output=True,timeout=420)
        (home/(label+'.log')).write_bytes(r.stdout+r.stderr)
        if r.returncode:
            print((r.stdout+r.stderr).decode('utf8','replace')[-1100:])
            raise RuntimeError(label)
        return r.stdout

    run('venv-asr',[sys.executable,'-m','venv','--system-site-packages',dest])
    run('deps-asr',[py,'-m','pip','install','--index-url','https://pypi.org/simple','--ignore-installed',
                    '--no-deps','--only-binary=:all:','--require-hashes','-r',deps])
    run('app-asr',[py,'-m','pip','install','--no-index','--no-deps',*[setup/n for n in install['wheels']]])
    doctor = json.loads(run('doctor-asr',[py,'-I','-m','llm_evidence_assistant','doctor']))
    assert doctor['legacy_manifest_sha256'] == install['doctor']['legacy_manifest_sha256']
    info = json.loads(run('preflight-asr',[py,'-I','-X','utf8','-c',"""
import json,sys
from llm_evidence_assistant.whisper_adapter_v1 import WhisperAdapter, DEFAULTS
a=WhisperAdapter(sys.argv[1],DEFAULTS)
print(json.dumps(dict(torch=a.torch.__version__,whisper=a.whisper.__version__,sources=len(a.sources))))
""",SOURCES]))
    report = dict(script=digest(Path(__file__)),source_lock=digest(LAB/'whisper-model-lock-v1.json'),
                  **info,worker_inherits_system_packages=True,installed_with_hash=pins,
                  app_wheels=install['wheels'],weights_sha256=digest(WEIGHT))
    (HERE/'part16-lab114-speech-env.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(info)


if __name__ == '__main__':
    main()
