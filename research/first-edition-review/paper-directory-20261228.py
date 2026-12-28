"""Serve the actual paper index and fifteen revised pages in a temporary VitePress project."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
from zipfile import ZipFile
import json,re,sys,subprocess,time
from part17_reader_zip import HERE,ROOT,read,write,digest
from paper_inputs_20261228 import blob

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
THEME=ROOT/'docs/.vitepress/theme'
PIN='0f84c2472c38258b1d1b60179fc9757e620ec434'
ruler=import_module('ruler-preview-20261228')
http=ruler.http
packs=["block-and-picture-20261228","surface-and-motion-20261228","seedance-editions-20261228","three-world-reports-20261228","gemini-comparisons-20261228"]


def prepare(work):
    rows=read(HERE/'paper-trace-20261228-after.json')['checked']
    paths=[row['path'] for row in rows]+['docs/zh-cn/papers/index.md']
    elements=set()
    for path in paths:
        src=ROOT/path
        assert src.read_bytes()==blob(PIN,path)
        elements.update(re.findall(r'<([A-Z]\w+)[ >\/]',src.read_text('utf8')))
        target=work/path[5:]
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(src.read_bytes())
    assert len(elements)==12
    public=work/'public'
    public.mkdir()
    (public/'favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    # Keep the original interactive data; no release archives are needed here.
    directories=['docs/public/labs/'+name+'/interactive/' for name in ('154-star-surface','155-doorway-world')]
    data=subprocess.check_output(['git','--no-replace-objects','archive','--format=zip',PIN,'--',*directories],cwd=ROOT)
    with ZipFile(BytesIO(data)) as z:
        names=[n for n in z.namelist() if not n.endswith('/')]
        for full in names:
            assert any(full.startswith(k) for k in directories)
            local=(work/full[5:]).resolve()
            assert local.is_relative_to(public)
            local.parent.mkdir(parents=True,exist_ok=True)
            with local.open('xb') as f:f.write(z.read(full))
    (work/'.vitepress/theme').mkdir(parents=True)
    config=ruler.CONFIG.replace('平均值复核','带读目录复核').replace('cleanUrls:true','cleanUrls:true,router:{prefetchLinks:false}')
    (work/'.vitepress/config.mjs').write_text(config,'utf8')
    entry=ruler.ENTRY.split('import ModeBoundaryLab')[0]
    for name in sorted(elements):
        entry+=f"import {name} from '../../../docs/.vitepress/theme/components/{name}.vue'\n"
        paths.append('docs/.vitepress/theme/components/'+name+'.vue')
    entry+='export default {extends:DefaultTheme,enhanceApp({app}) {\n'
    entry+=''.join(f"  app.component('{name}',{name})\n" for name in sorted(elements))+'}}\n'
    (work/'.vitepress/theme/index.js').write_text(entry,'utf8')
    paths+=['docs/.vitepress/theme/'+name for name in
            ['data/catalog.json','data/reader-catalog.data.js','branch-labs.css','style.css','upstream.css']]
    proc=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],
                        cwd=ROOT,capture_output=True,timeout=210)
    if proc.returncode:raise RuntimeError((proc.stdout+proc.stderr).decode('utf8','replace')[-860:])
    files={path:digest(ROOT/path) for path in paths}
    return files,len(names)


def examine(work,cli):
    files,assets=prepare(work)
    folder=work/'.vitepress/dist'
    groups={}
    for stem in packs:
        for _,pair in read(HERE/(stem+'-probes.json'))['terms']:
            key,id=pair.split('#')
            groups.setdefault(key,[]).append(id)
            raw=(folder/'zh-cn/papers'/(key+'.html')).read_text('utf8')
            assert raw.count('id="'+id+'"')==1 and 'class="katex-error"' not in raw
    assert len(groups)==15 and sum(map(len,groups.values()))==17
    primary=read(HERE/'seedance-editions-20261228-probes.json')['originals']
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',groups=groups,
                primary=primary,folder=work.as_posix())
    script=work/'browser.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,folder):
        results=http.cli_run.exercise(str(cli),script)
    assert not results['errors'],results['errors'][:4]
    assert len(results['cards'])==6 and len(results['pages'])==30
    assert len(results['headings'])==34 and len(results['questions'])==180
    shots={name:digest(work/name) for name in results['pictures']}
    print(work.name,shots,flush=True)
    if '--hold' in sys.argv:
        due=time.monotonic()+420
        while not (work/'release').exists():
            if time.monotonic()>due:raise TimeoutError('checking screenshots')
            time.sleep(2)
    return dict(base=PIN,previewOnly=True,uploaded=False,files=files,assets=assets,program=digest(SELF),driver=digest(JS),
                cli=subprocess.check_output(['node',str(cli),'--version']).decode().strip(),visits=results,screens=shots)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='papers-preview-',dir=ROOT) as name:
        print(Path(name).name,flush=True)
        record=examine(Path(name),Path(sys.argv[1]).resolve(strict=True))
    assert not Path(name).exists()
    write(SELF.with_suffix('.json'),dict(released=True,**record))
