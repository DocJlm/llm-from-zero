"""Measure the affected published Markdown fragments at two font sizes and four widths."""
from importlib import import_module
from tempfile import TemporaryDirectory
from pathlib import Path
from hashlib import sha256
import sys,json,re,time,subprocess
from part17_reader_zip import ROOT,HERE,read,write,digest
from paper_inputs_20261228 import blob

SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
prior=read(HERE/'paper-directory-20261228.json')
ruler=import_module('ruler-preview-20261228')
http=ruler.http
style=ROOT/'docs/.vitepress/theme/style.css'
pin=prior['base']


def sample(w,cli):
    (w/'.vitepress/theme').mkdir(parents=True)
    (w/'public').mkdir()
    (w/'public/favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    (w/'.vitepress/config.mjs').write_text(ruler.CONFIG,'utf8')
    (w/'.vitepress/theme/index.js').write_text(ruler.ENTRY.split('import ModeBoundaryLab')[0]+'export default DefaultTheme\n','utf8')
    snippets={}
    current={}
    for item in prior['visits']['headings']:
        if not item['chunks']:continue
        key='docs/zh-cn/papers/'+item['slug']+'.md'
        path=ROOT/key
        original=blob(pin,key)
        assert sha256(original).hexdigest()==prior['files'][key]
        current[key]=digest(path)
        md=path.read_text('utf8')
        anchor=item['id']
        start=md.rindex('### ',0,md.index('{#'+anchor+'}'))
        end=start+re.search(r'\n#{2,3} ',md[start:]).start()
        assert end>start
        block=md[start:end]
        # Only the paragraphs, equations and tables are under test.
        snippets[anchor]=re.sub(r'<[A-Z]\w*[^>]*?/>','',block)
    assert len(snippets)==8
    # Distinct chapters have distinct DOM parents. Keep sibling selectors local to each excerpt.
    page='# 公式与表格\n\n'+'\n\n'.join('<div>\n\n'+s+'\n\n</div>' for s in snippets.values())
    (w/'index.md').write_text(page,'utf8')
    r=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',w.name],
                     cwd=ROOT,capture_output=True,timeout=160)
    if r.returncode:raise RuntimeError((r.stderr+r.stdout).decode('utf8','replace')[:800])
    site=w/'.vitepress/dist'
    cfg=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=w.as_posix(),ids=list(snippets))
    script=w/'widths.js'
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with http.serve(w,site):visits=http.cli_run.exercise(str(cli),script)
    assert not visits['errors'] and len(visits['rows'])==64
    shots={name:digest(w/name) for name in visits['shots']}
    print(len(shots),w.name,flush=True)
    if '--hold' in sys.argv:
        until=time.monotonic()+420
        while not (w/'release').exists():
            if time.monotonic()>until:raise TimeoutError('visual assessment')
            time.sleep(2)
    return dict(base=pin,current=current,css=digest(style),input=digest(w/'index.md'),shots=shots,checks=visits['rows'],driver=digest(JS),
                program=digest(SELF),prior=digest(HERE/'paper-directory-20261228.json'),subset=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='widths-preview-',dir=ROOT) as t:
        w=Path(t)
        print(w.name,flush=True)
        data=sample(w,Path(sys.argv[1]).resolve())
    assert not w.exists()
    write(SELF.with_suffix('.json'),dict(data,released=True))
