"""Rebuild three pinned browser clients, compare with shipped installers and a no-polyfill control."""
from hashlib import sha1, sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json, subprocess, sys, tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = '31e1abc17c53c1c6972036bb5e07bbf73373448f'
EARLY = '378cb55f028a7245a7f62b307e282cd6c8903c83'
STUDY = 'labs/96-assistant-delivery/ui/'
EVIDENCE = 'labs/114-multimodal-evidence/ui/'
HISTORIC = 'labs/114-multimodal-evidence/distribution-v1/ui/'
STUDY_ZIP = 'labs/assistant-workbook/assistant-workbook.zip'
EVIDENCE_ZIP = 'labs/114-evidence/llm-evidence-assistant-0.1.0.dev2-local.zip'
NOTICE = ROOT/'docs/public/notices/browser-MIT.txt'
NAME = 'browser-MIT.txt'
INPUTS = [(BASE, STUDY, STUDY_ZIP, 'llm_study_assistant'),
          (EARLY, STUDY, EVIDENCE_ZIP, 'llm_study_assistant'),
          (BASE, EVIDENCE, EVIDENCE_ZIP, 'llm_evidence_assistant'),
          (BASE, HISTORIC, None, None)]
PROBE = """
import {build} from 'vite'
import {createHash} from 'node:crypto'
import {resolve} from 'node:path'
const root=resolve(process.argv[2])
const rows=[]
for(const disabled of [false,true]){
  const results=await build({root, logLevel:'error', build:{write:false,
    ...(disabled?{modulePreload:{polyfill:false}}:{})}})
  const entries=results.output.filter(r=>r.type==='chunk' && r.isEntry)
  if(entries.length!==1) throw Error(root)
  const js=entries[0].code
  const active=js.startsWith('(function(){')&&js.includes('link[rel="modulepreload"]')
  const modules=Object.keys(entries[0].modules).filter(id=>id.includes('modulepreload-polyfill'))
  if(active===disabled || modules.length!==Number(active)) throw Error('inconsistent entry')
  const sha=value=>createHash('sha256').update(value).digest('hex')
  const prefix=active ? js.slice(0,js.indexOf('})();')+5):''
  if(active && (!prefix.includes('MutationObserver') || !prefix.includes('fetch('))) throw Error('prefix')
  rows.push({disabled,file:entries[0].fileName,bytes:Buffer.byteLength(js),sha256:sha(js),
    rest:sha(js.slice(prefix.length)),polyfill:active,prefixBytes:prefix.length,prefixSHA256:active?sha(prefix):null})
}
console.log(JSON.stringify(rows))
"""

def digest(b):
    return sha256(b).hexdigest()

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)

def read_at(pin, path):
    return git('show',pin+':'+path)

def signatures(rows):
    return {p:(v['version'],v['integrity']) for p,v in rows.items() if p}

def check_notice():
    b=NOTICE.read_bytes()
    assert digest(b)=='77f820ed65c57e67c3a030d4852b9cc093ad647301ed8eb65e0a0f3f7cbab151'
    origin=b.split(b'0.12.0/LICENSE\n\n')[1].split(b'\n2. Vite 7.3.6 core')[0]
    assert sha1(b'blob '+str(len(origin)).encode()+bytes([0])+origin).hexdigest()=='e67426b5f4157427f0e5ab00547c0b726c5b56bf'
    assert digest(origin)=='13dc18f97f767475f7ad48fdd12a2e45be30fb309c604730f406f625cf7d8f7f'
    return digest(b)

def files(name,raw):
    if name.endswith('.whl'):
        with ZipFile(BytesIO(raw)) as z:
            assert len(z.namelist())==len(set(z.namelist())) and z.testzip() is None
            return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    with tarfile.open(fileobj=BytesIO(raw),mode='r:gz') as t:
        rows=[i for i in t if i.isfile()]
        assert len(rows)==len({i.name for i in rows})
        return {i.name:t.extractfile(i).read() for i in rows}

def check_installers(package, prefix, module, ui, entry):
    data=read_at(BASE,'docs/public/'+package)
    result=[]
    with ZipFile(BytesIO(data)) as z:
        for n in z.namelist():
            if not Path(n).name.startswith(prefix+'-') or not n.endswith(('.whl','.tar.gz')):
                continue
            payload=z.read(n)
            material=files(n,payload)
            names=[k for k in material if k.endswith('/'+entry['file'])]
            assert len(names)==1 and digest(material[names[0]])==entry['sha256']
            assert all(b'2018-2021 Guy Bedford' not in v for v in material.values())
            for f in ('Vue','Vue-reactivity','Vue-runtime-dom','Vue-runtime-core','Vue-shared'):
                item=prefix+'/licenses/'+f+'-MIT.txt'
                assert material[item if n.endswith('.whl') else n.split('/')[-1][:-7]+'/src/'+item]==(module/'vue/LICENSE').read_bytes()
            if n.endswith('.tar.gz'):
                for path,blob in ui.items():
                    if path.startswith('src/') or path in ('package-lock.json','vite.config.js','index.html'):
                        assert material[n.split('/')[-1][:-7]+'/ui/'+path]==blob
            result.append(dict(path=n,sha256=digest(payload),entry=names[0]))
    assert len(result)==(2 if package==STUDY_ZIP else 1)
    return dict(package=package,sha256=digest(data),installers=result)

def rebuild(work):
    sandbox=work/'client'
    sandbox.mkdir()
    (sandbox/'probe.mjs').write_text(PROBE,'utf8')
    common=None
    observations=[]
    for i,(revision,folder,archive,prefix) in enumerate(INPUTS):
        root=sandbox/str(i)
        names=git('ls-tree','-r','--name-only',revision,'--',folder).decode().splitlines()
        assert names and all(p.startswith(folder) and '..' not in p for p in names)
        ui={path[len(folder):]:read_at(revision,path) for path in names}
        for name,body in ui.items():
            target=root/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(body)
        lock=json.loads(ui['package-lock.json'])['packages']
        modules=ROOT/STUDY/'node_modules'
        if common is None:
            common=signatures(lock)
            for name in ['package-lock.json','package.json']:
                (sandbox/name).write_bytes(ui[name])
            installed=json.loads((modules/'.package-lock.json').read_bytes())['packages']
            for name,pair in signatures(installed).items():
                assert pair==common[name]
                assert json.loads((modules.parent/name/'package.json').read_bytes())['version']==pair[0]
            assert all(lock[k].get('optional') for k in common.keys()-installed.keys())
            for key,ver in [('vite','7.3.6'),('@vitejs/plugin-vue','6.0.9'),('vue','3.5.29'),('rollup','4.64.0')]:
                assert json.loads((modules/key/'package.json').read_bytes())['version']==ver==common['node_modules/'+key][0]
            license_file=(modules/'vite/LICENSE.md').read_bytes()
            core=license_file.split(b'# Licenses of bundled dependencies')[0]
            assert core[core.index(b'MIT License'):].rstrip()+b'\n' in NOTICE.read_bytes()
            assert (modules/'@vitejs/plugin-vue/LICENSE').read_bytes() in NOTICE.read_bytes()
            assert digest((modules/'vue/LICENSE').read_bytes())=='1bb85cc9b13b81ef41c81c51866172fc345e0503c86726a6755b796590b70175'
        assert signatures(lock)==common
        default,control=json.loads(subprocess.check_output(
            ['node','probe.mjs',str(root)],cwd=sandbox,timeout=90))
        assert default['polyfill'] and not control['polyfill'] and default['sha256']!=control['sha256']
        assert default['bytes']-control['bytes']==default['prefixBytes']==710
        if archive is None:
            live=observations[2]
            assert live['default']['sha256']!=default['sha256']
            changed=sorted(k for k in ui if k.startswith('src/') and live['ui'].get(k)!=digest(ui[k]))
            assert changed==['src/EvidenceApp.vue']
            observed=dict(archiveMatch=False,changedInsideSrc=changed,installers=[])
        else:
            observed=check_installers(archive,prefix,modules,ui,default)
        observations.append(dict(pin=revision,root=folder,ui={k:digest(v) for k,v in ui.items()},
                                 default=default,control=control,**observed))
    return dict(sources=observations,lockPackages=len(common),installed=len(installed),notice=check_notice(),
                author=BASE,driver=digest(Path(__file__).read_bytes()))

if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='browser-notices-',dir=ROOT/STUDY) as directory:
        result=rebuild(Path(directory))
    assert not Path(directory).exists()
    report=Path(__file__).with_suffix('.json')
    rendered=(json.dumps(dict(result,removed=True),ensure_ascii=False,indent=2)+'\n').encode()
    if sys.argv[1:]==['--record']:
        with report.open('xb') as out:out.write(rendered)
    assert report.read_bytes()==rendered
    for r in result['sources']:
        print(r['default']['file'],r['default']['bytes'],r['control']['bytes'],len(r['installers']))
