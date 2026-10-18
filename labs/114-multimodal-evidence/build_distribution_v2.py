"""Project the source application into a new package; never overwrite an old build."""
from pathlib import Path
import argparse,ast,hashlib,json,os,re,shutil,subprocess,sys,tarfile,traceback,zipfile

LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[1]
ENTRIES=['web_cli_v1','workspace_cli_v3','model_cli_v3','asr_cli_v1','import_bundle_v1','resolve_v1']
sha=lambda b:hashlib.sha256(b).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v,encoding='utf-8',newline='\n')
def jsonwrite(p,v):write(p,json.dumps(v,ensure_ascii=False,indent=2)+'\n')

INIT='''"""Installed, source-bound evidence application."""
__version__ = '0.1.0.dev1'
from .release_identity import verify
RELEASE = verify(__version__)
'''
IDENTITY='''"""Local integrity checks, not a signature or an adversarial trust boundary."""
from pathlib import Path
from importlib.metadata import distribution,version
import hashlib,json,re

def verify(expected):
    root=Path(__file__).resolve().parent
    dist=distribution('llm-evidence-assistant')
    if dist.version!=expected or Path(dist.locate_file('llm_evidence_assistant/__init__.py')).resolve()!=root/'__init__.py':
        raise RuntimeError('evidence_distribution_identity')
    raw=(root/'package-manifest.json').read_bytes();value=json.loads(raw)
    if value.get('schema')!='lab114.package.v1' or value.get('version')!=expected:raise RuntimeError('evidence_manifest_identity')
    declared={}
    for item in value['files']:
        name=item['path']
        if not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',name) or any(p in ('.','..','__pycache__') for p in name.split('/')) or name in declared:raise RuntimeError('evidence_manifest_path')
        body=(root/name).read_bytes()
        if len(body)!=item['bytes'] or hashlib.sha256(body).hexdigest()!=item['sha256']:raise RuntimeError('evidence_package_integrity: '+name)
        declared[name]=item
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='package-manifest.json'}
    if actual!=set(declared):raise RuntimeError('evidence_package_members')
    for name,pin in [('Pillow','12.3.0'),('jsonschema','4.26.0')]:
        if version(name)!=pin:raise RuntimeError('evidence_dependency_version: '+name)
    return {'version':expected,'manifest_sha256':hashlib.sha256(raw).hexdigest(),'members':len(declared),'package_root':str(root)}
'''
BRIDGE='''"""Use the unchanged installed Lab96 distribution; no checkout lookup."""
from pathlib import Path
from importlib.metadata import distribution
import hashlib
from llm_study_assistant import store as legacy_store,jsonio as legacy_jsonio
from llm_study_assistant.resources import validate,release_manifest
from llm_study_assistant.store import Store
from llm_study_assistant.jsonio import AppError,obj
from llm_study_assistant.runtime import Runtime

EXPECTED={'store.py':'315ea409812f7d47fe00341eec4c948f3f9b78f2de9aa8b13809f4e8124860b7','jsonio.py':'0e5820593b4bb680ad4ec0d17c4aa5550a505039a634f538b4af7a8c53bd96f9'}
dist=distribution('llm-study-assistant')
if dist.version!='0.1.0.dev1':raise RuntimeError('legacy_distribution_version')
for module,name in [(legacy_store,'store.py'),(legacy_jsonio,'jsonio.py')]:
    path=Path(module.__file__).resolve()
    if path!=Path(dist.locate_file('llm_study_assistant/'+name)).resolve() or hashlib.sha256(path.read_bytes()).hexdigest()!=EXPECTED[name]:raise RuntimeError('legacy_distribution_identity: '+name)
LEGACY_RELEASE=release_manifest(required=True)
'''
CLI='''"""Installed entry points. Commands delegate to the source-bound implementations."""
import importlib,json,sys
from importlib.metadata import version
from . import RELEASE

COMMANDS={'serve':'web_cli_v1','workspace':'workspace_cli_v3','model':'model_cli_v3','asr':'asr_cli_v1','import':'import_bundle_v1','resolve':'resolve_v1'}
def main():
    if len(sys.argv)<2 or sys.argv[1] in ('-h','--help'):
        print('llm-evidence {doctor,serve,workspace,model,asr,import,resolve} [arguments]');return 0
    command=sys.argv[1]
    if command=='doctor':
        if len(sys.argv)!=2:raise SystemExit('doctor takes no arguments')
        from .legacy_bridge_v1 import LEGACY_RELEASE
        from .web_service_v1 import load_assets
        print(json.dumps({'release':RELEASE,'legacy_manifest_sha256':LEGACY_RELEASE[1],'web_assets':len(load_assets()),'dependencies':{n:version(n) for n in ('llm-study-assistant','Pillow','jsonschema')},'model_loaded':False},ensure_ascii=False));return 0
    if command not in COMMANDS:raise SystemExit('Unknown command: '+command)
    sys.argv=[sys.argv[0],*sys.argv[2:]]
    return importlib.import_module('.'+COMMANDS[command],__package__).main()
'''
REFRESH='''"""Refresh identity after an intentional source or frontend change, before building."""
from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parents[1]/'src/llm_evidence_assistant'
files=[{'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='package-manifest.json']
(root/'package-manifest.json').write_bytes(json.dumps({'schema':'lab114.package.v1','version':'0.1.0.dev1','files':files},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
print(json.dumps({'package_members':len(files)}))
'''

def project(out):
    out.mkdir(parents=True,exist_ok=False);pkg=out/'src/llm_evidence_assistant';pkg.mkdir(parents=True)
    pending=list(ENTRIES);modules={}
    while pending:
        name=pending.pop()
        if name in modules:continue
        raw=(LAB/(name+'.py')).read_bytes();tree=ast.parse(raw);deps={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.module and (LAB/(n.module+'.py')).is_file()}
        modules[name]=(raw,tree);pending.extend(deps)
    transforms=[]
    for name,(raw,tree) in sorted(modules.items()):
        if name=='legacy_bridge_v1':new=BRIDGE;mode='new installed-distribution bridge'
        else:
            new=raw.decode('utf-8')
            for dep in modules:new=re.sub(r'(?m)^(\s*from )'+re.escape(dep)+r'( import )',r'\1.'+dep+r'\2',new)
            changed=ast.parse(new)
            for n in ast.walk(changed):
                if isinstance(n,ast.ImportFrom) and n.module in modules:n.level=0
            assert ast.dump(changed)==ast.dump(tree),name
            mode='relative internal imports only; AST equivalent after restoring import levels'
        write(pkg/(name+'.py'),new)
        transforms.append({'module':name,'source_bytes':len(raw),'source_sha256':sha(raw),'package_sha256':sha((pkg/(name+'.py')).read_bytes()),'change':mode})
    for name,text in [('__init__.py',INIT),('__main__.py','from .cli import main\nraise SystemExit(main())\n'),('release_identity.py',IDENTITY),('cli.py',CLI)]:write(pkg/name,text)
    for name in ('qwen-model-lock-v1.json','whisper-model-lock-v1.json','web-assets-v1.json'):shutil.copyfile(LAB/name,pkg/name)
    shutil.copytree(LAB/'web-v1',pkg/'web-v1')
    licenses=pkg/'licenses';shutil.copytree(ROOT/'labs/96-assistant-delivery/src/llm_study_assistant/licenses',licenses)
    shutil.copyfile(LAB/'ui/SOURCES.md',licenses/'Lab114-UI-SOURCES.md')
    write(licenses/'NOTICE.md','''# Lab114来源与许可

《零基础入门大模型》原创实验与easy-vibe衍生阅读样式按CC BY-NC-SA4.0，原作者与改动见Lab114-UI-SOURCES.md及THIRD_PARTY_NOTICES.md。Vue运行时代码的原MIT许可逐件保留。复用未改Lab96作为单独依赖；其旧来源声明与依赖许可在依赖包中。

本包只含原创运行层、界面与模型身份清单，不含上游论文/教程/Whisper源码、模型权重、字体、TTS音频或用户工作库。Pillow/jsonschema由安装器独立取得，遵守各自发行许可。复制的旧license-sources.json仅描述旧许可文件的原始来源，不描述本文件的新字节。
''')
    # Keep the original notice too; don't overwrite attribution history.
    shutil.copyfile(ROOT/'labs/96-assistant-delivery/src/llm_study_assistant/licenses/NOTICE.md',licenses/'Lab96-NOTICE.md')
    shutil.copytree(LAB/'ui',out/'ui',ignore=shutil.ignore_patterns('node_modules'))
    for name in ('vite.config.js','build-manifest.mjs'):
        p=out/'ui'/name;write(p,p.read_text(encoding='utf-8').replace('../web-v1','../src/llm_evidence_assistant/web-v1'))
    write(out/'tools/refresh_manifest.py',REFRESH)
    write(out/'pyproject.toml','''[build-system]
requires = ["setuptools==84.0.0"]
build-backend = "setuptools.build_meta"

[project]
name = "llm-evidence-assistant"
version = "0.1.0.dev1"
description = "Local image and audio evidence, explicit review and immutable study notes"
requires-python = ">=3.12"
dependencies = ["llm-study-assistant==0.1.0.dev1", "Pillow==12.3.0", "jsonschema==4.26.0"]
license = "CC-BY-NC-SA-4.0"
license-files = ["src/llm_evidence_assistant/licenses/*.md", "src/llm_evidence_assistant/licenses/*.txt"]
readme = "README.md"

[project.scripts]
llm-evidence = "llm_evidence_assistant.cli:main"

[tool.setuptools]
package-dir = {"" = "src"}
include-package-data = false

[tool.setuptools.packages.find]
where = ["src"]
include = ["llm_evidence_assistant"]
namespaces = false

[tool.setuptools.package-data]
llm_evidence_assistant = ["*.json", "web-v1/index.html", "web-v1/assets/*", "licenses/*"]
''')
    write(out/'MANIFEST.in','include README.md source-projection.json\nrecursive-include src *.py *.json *.html *.js *.css *.svg *.md *.txt\nrecursive-include ui *.vue *.js *.mjs *.json *.html *.css *.svg *.md\ninclude tools/refresh_manifest.py\nprune ui/node_modules\nglobal-exclude *.pyc\n')
    write(out/'README.md','''# 证据笔记：独立安装源码

本包属于《零基础入门大模型》Lab114。先安装随课程提供的未改llm-study-assistant==0.1.0.dev1轮子，再安装本轮子；Pillow12.3.0/jsonschema4.26.0由pip解决。旧依赖不承诺已发布到PyPI，不要凭包名猜下载地址。课程发行目录给出两轮子的实际SHA。

安装后执行llm-evidence doctor，或python -m llm_evidence_assistant doctor。首次启动：

```powershell
llm-evidence serve --workspace ./my-study --initialize --connection-file ./session-001.json
```

在浏览器打开输出origin，使用本次连接文件中的capability。重开同库去掉--initialize并换新连接文件名。Ctrl+C停止；可用--stop-file指定尚不存在的文件，在文件出现后收尾。界面上传自己的RGB PNG/PCM16单声道WAV，只接收文件字节。勾选材料、写问题、明确操作者观察、回看依据、逐句审核，再独立保存。旧笔记保存时的审核状态不被后来的审核覆盖。

workspace/model/asr/import/resolve透传原实验对应命令，运行各命令--help查看字段。基础包没有Torch/Transformers/Whisper或权重。配置--qwen-python或--asr-python时，目标Python环境也须安装同一新包和旧依赖；模型源/元数据/权重身份按包内两个锁文件核对，不由程序自动下载。缺依赖失败不能称模型执行成功。

制作状态与实际验收见主项目研究记录。本源码包含完整预编译前端；从sdist执行python -m build可构建。修改ui时在ui执行npm ci --ignore-scripts --no-audit --no-fund和npm run build，随后从项目根执行python tools/refresh_manifest.py，再构建。改业务代码同样需显式刷新清单。身份清单用于核对发行完整性，不是签名或对本机文件修改者的隔离。

Python运行层源映射见source-projection.json，17个复用模块仅改相对导入，bridge另接已安装旧包，另有新入口/身份检查。无权重、原始录音、数据库、凭据、上游教程快照或第三方字体。原作者/许可见包内licenses；界面继续基于Vue和easy-vibe衍生样式，无原站品牌/备案背书。
''')
    jsonwrite(out/'source-projection.json',{'schema':'lab114.projection.v1','modules':transforms,'source_root_description':'Lab114 source tree; paths are documentation only','legacy_wheel_sha256':'0d82e3cc827d95a06899b5409d361751c01f4fefdc0e1a649611a934bffb4a06'})
    subprocess.run([sys.executable,str(out/'tools/refresh_manifest.py')],check=True)
    return pkg

def main():
    p=argparse.ArgumentParser();p.add_argument('--project',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--existing-project',action='store_true');a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);report={'passed':False,'installed':False,'published':False,'commands':[]}
    try:
        project_root=a.project.resolve();pkg=project_root/'src/llm_evidence_assistant' if a.existing_project else project(project_root)
        shutil.copyfile(Path(__file__),out/Path(__file__).name)
        cmd=[sys.executable,'-X','utf8','-m','build','--outdir',str(out)]
        run=subprocess.run(cmd,cwd=project_root,capture_output=True,timeout=240,env={**os.environ,'PYTHONUTF8':'1','PYTHONIOENCODING':'utf-8'})
        (out/'build-stdout.raw').write_bytes(run.stdout);(out/'build-stderr.raw').write_bytes(run.stderr)
        jsonwrite(out/'build-command.json',{'argv':cmd,'cwd':str(project_root),'exit_code':run.returncode,'stdout':run.stdout.decode('utf-8',errors='replace'),'stderr':run.stderr.decode('utf-8',errors='replace')})
        assert run.returncode==0,run.stderr[-2000:]
        manifest=json.loads((pkg/'package-manifest.json').read_bytes());expected={e['path']:e for e in manifest['files']}
        wheels=list(out.glob('*.whl'));sdists=list(out.glob('*.tar.gz'));assert len(wheels)==len(sdists)==1
        archives=[]
        for file in [sdists[0],wheels[0]]:
            if file.suffix=='.whl':
                with zipfile.ZipFile(file) as z:members={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
                prefix='llm_evidence_assistant/'
                metadata=next(v.decode() for k,v in members.items() if k.endswith('.dist-info/METADATA'))
                for requirement in ['llm-study-assistant==0.1.0.dev1','Pillow==12.3.0','jsonschema==4.26.0']:assert 'Requires-Dist: '+requirement in metadata
                report['wheel_metadata']=metadata
            else:
                with tarfile.open(file) as t:members={m.name:t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
                top=next(iter(members)).split('/')[0]+'/';prefix=top+'src/llm_evidence_assistant/'
                for name in ['ui/src/EvidenceApp.vue','ui/package-lock.json','tools/refresh_manifest.py','source-projection.json']:assert top+name in members,name
            bundled={k[len(prefix):]:v for k,v in members.items() if k.startswith(prefix)}
            assert set(bundled)==set(expected)|{'package-manifest.json'}
            for n,e in expected.items():assert len(bundled[n])==e['bytes'] and sha(bundled[n])==e['sha256'],n
            assert bundled['package-manifest.json']==(pkg/'package-manifest.json').read_bytes()
            assert not any(any(p in n.split('/') for p in ['node_modules','.references','.venv','results','local-data','__pycache__']) or n.endswith(('.pyc','.sqlite3','.safetensors','.pt','.wav')) for n in members)
            archives.append({'file':file.name,'bytes':file.stat().st_size,'sha256':sha(file.read_bytes()),'members':[{'path':n,'bytes':len(v),'sha256':sha(v)} for n,v in sorted(members.items())]})
        jsonwrite(out/'archives.json',archives)
        report.update(passed=True,wheel_built_from_sdist=True,package_members=len(expected),package_manifest_sha256=sha((pkg/'package-manifest.json').read_bytes()),archives=[{k:v for k,v in d.items() if k!='members'} for d in archives])
    except Exception:report['error']=traceback.format_exc()
    jsonwrite(out/'report.json',report);print(json.dumps({k:v for k,v in report.items() if k not in ('commands','wheel_metadata')},ensure_ascii=False));return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
