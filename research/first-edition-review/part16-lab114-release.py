"""Rebuild Lab114 dev2 using the original source projection, keeping the Lab96 wheel byte-for-byte."""
from hashlib import sha256
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'labs/114-multimodal-evidence'
sys.path.insert(0,str(LAB))
import build_distribution_v2 as builder

FIRST = LAB/'results/llm-evidence-assistant-0.1.0.dev1-local.zip'
VERSION = '0.1.0.dev2'


def digest(b):
    return sha256(b).hexdigest()


def main():
    assert digest(FIRST.read_bytes())=='98f9d9a7b2591fab68dd735d148d433386a5cf413950675b95d72ebae4c43d00'
    tmp = Path(tempfile.mkdtemp(dir=ROOT/'.references/part16-evidence',prefix='release-'))
    project, output = tmp/'project',tmp/'out'
    pkg = builder.project(project)
    for path, field in [(pkg/'__init__.py',"__version__ = '0.1.0.dev1'"),
                        (project/'pyproject.toml','version = "0.1.0.dev1"'),
                        (project/'tools/refresh_manifest.py',"'version':'0.1.0.dev1'")]:
        data = path.read_text(encoding='utf8')
        assert data.count(field)==1
        builder.write(path,data.replace(field,field.replace('0.1.0.dev1',VERSION)))
    subprocess.run([sys.executable,project/'tools/refresh_manifest.py'],check=True)
    env = dict(os.environ,PIP_INDEX_URL='https://pypi.org/simple',PYTHONUTF8='1')
    subprocess.run([sys.executable,'-B','-X','utf8',builder.__file__,'--existing-project',
                    '--project',project,'--output',output],env=env,check=True)
    report=json.loads((output/'report.json').read_bytes())
    assert report['passed'] and report['wheel_built_from_sdist']
    wheel, = output.glob('*.whl')
    sdist, = output.glob('*.tar.gz')
    assert VERSION in wheel.name
    site=ROOT/'docs/public/labs/114-evidence'
    with ZipFile(FIRST) as z:
        source = {n:z.read(n) for n in z.namelist() if n!='SHA256SUMS.json'}
    old = next(n for n in source if n.startswith('llm_evidence_'))
    oldbytes=source.pop(old)
    (tmp/'old.whl').write_bytes(oldbytes)
    with ZipFile(tmp/'old.whl') as a, ZipFile(wheel) as b:
        def stable(z):
            return {n:digest(z.read(n)) for n in z.namelist() if n.startswith('llm_evidence_assistant/') and
                    not n.startswith('llm_evidence_assistant/web-v1/') and
                    Path(n).name not in ['__init__.py','web-assets-v1.json','package-manifest.json']}
        assert stable(a)==stable(b)
        identical=len(stable(a))
        assert all(b.read(n)==a.read(n) for n in a.namelist() if '/licenses/' in n and '.dist-info/' not in n)
    source[wheel.name]=wheel.read_bytes()
    guide=source['INSTALL.md'].decode('utf8').replace(old,wheel.name)
    guide+='\n本次更新只升级证据笔记到 0.1.0.dev2。底层学习助手仍用 0.1.0.dev1。请在新目录安装，避免混用两次下载的文件。保存后请等工作库刷新完成，再打开笔记或编辑下一修订。若保存响应没有送达，可查询这次保存的回执。\n'
    source['INSTALL.md']=guide.encode()
    manifest = dict(files=[dict(file=n,bytes=len(data),sha256=digest(data)) for n,data in sorted(source.items())],
                    model_weights_included=False,offline_dependency_bundle=False)
    source['SHA256SUMS.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    archive=tmp/FIRST.name.replace('0.1.0.dev1',VERSION)
    with ZipFile(archive,'w') as z:
        for n,data in sorted(source.items()):
            z.writestr(ZipInfo(n,(2026,12,9,0,0,0)),data,compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as z:
        assert z.testzip() is None and {n:z.read(n) for n in z.namelist()}==source
    proof=dict(builder=digest(Path(builder.__file__).read_bytes()),release_code=digest(Path(__file__).read_bytes()),
               previous=digest(FIRST.read_bytes()),version=VERSION, package_members=report['package_members'],
               package_manifest_sha256=report['package_manifest_sha256'],archives=report['archives'],
               unchanged_non_ui_files=identical,ui=digest((LAB/'ui/src/EvidenceApp.vue').read_bytes()),
               compiled=json.loads((LAB/'web-assets-v1.json').read_bytes()),download=digest(archive.read_bytes()),
               files=manifest['files'])
    assert not (site/FIRST.name).exists() or (site/FIRST.name).read_bytes()==FIRST.read_bytes()
    release=HERE/'part16-lab114-source'
    release.mkdir(exist_ok=True)
    shutil.copyfile(sdist,release/sdist.name)
    shutil.copyfile(output/'archives.json',release/'archives.json')
    builder.jsonwrite(HERE/'part16-lab114-release.json',proof)
    shutil.copyfile(archive,site/archive.name)
    (site/'INSTALL.txt').write_bytes(source['INSTALL.md'])
    if (site/FIRST.name).exists():
        (site/FIRST.name).unlink()
    hashes=site/'SHA256SUMS.txt'
    names=[line.split()[1].replace(FIRST.name,archive.name) for line in hashes.read_text().splitlines()]
    assert set(names)=={p.name for p in site.iterdir() if p.name not in ('ORIGIN.txt','SHA256SUMS.txt')}
    hashes.write_bytes(''.join(f"{digest((site/n).read_bytes())}  {n}\n" for n in names).encode())
    print(archive.name,proof['download'])


if __name__ == '__main__':
    main()
