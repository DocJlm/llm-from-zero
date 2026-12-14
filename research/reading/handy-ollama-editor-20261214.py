"""Verify animation encodings, file targets and two isolated React SSR implementations."""
from io import BytesIO
import json
import os
from pathlib import Path
from subprocess import check_output
from PIL import Image, ImageSequence

from systems_mixed_batch import MixedBatch
from systems_media_evidence import read, tree, digest

REPO = 'datawhalechina/handy-ollama'
PRIOR = 'd71e1820ac352c88b5193142c86acf034e5dac4854b48fa7a576b231a088e0b9'
FRAMES = {1080:335,1101:270,1102:79,1103:334,1104:329}
DETAIL = {1080:[112,284,334],1101:[49,269],1102:[37,78],1103:[166,333],1104:[102,328]}


def motion(i, raw):
    with Image.open(BytesIO(raw)) as im:
        assert im.format=='GIF'
        delays = []
        for frame in ImageSequence.Iterator(im):
            frame.load()
            delays.append(frame.info['duration'])
        assert len(delays)==FRAMES[i] and max(DETAIL[i])<len(delays)
        return dict(encoding=im.format, size=list(im.size), frames=len(delays),
                    duration_ms=sum(delays), viewed_larger_zero_based=DETAIL[i])


def selection(batch):
    src = batch.document(r'docs/C7/1\. .*\.md').splitlines()
    config = json.loads('\n'.join(src[71:89]))
    chat, = config['models']
    options = [chat,config['tabAutocompleteModel'],config['embeddingsProvider']]
    assert [x['provider'] for x in options]==['ollama']*3
    models = [x['model'] for x in options]
    assert models == ['AUTODETECT','starcoder2:3b','nomic-embed-text']
    candidates = sorted(p for p in tree(REPO)[1] if Path(p).name.lower()=='readme.md')
    assert len(candidates)==5
    versions = {}
    for name in ['README.md','docs/README.md']:
        text = batch.corpus.document(REPO,name).decode('utf-8-sig')
        lines = text.splitlines()
        exact = [n for n,line in enumerate(lines,1) if line.strip()=='</a>']
        assert len(exact)==1 and exact[0]<len(lines)
        assert '## 总结' not in text and text.count('</a>')==4
        versions[name] = dict(lines=len(lines), exact_lines=exact,
                              occurrences=text.count('</a>'), has_summary=False)
    return dict(roles=models,candidates=candidates,targets=versions)


JS = r"""
const root = process.argv[1]
const react = require(root + '/node_modules/react')
const server = require(root + '/node_modules/react-dom/server')
const h = react.createElement
function sample(withOrder, asyncScript) {
  const style = () => h('style', withOrder ? {href:'library', precedence:'medium'} : {href:'library'}, '.day{color:olive}')
  const script = () => h('script',{src:'/library.js',async:asyncScript})
  return server.renderToString(h('main',null,
    h('section',null,style(),script()),
    h('article',null,style(),script())))
}
const out = []
for (const p of [false,true]) for (const a of [false,true])
  out.push({order:p,async:a,markup:sample(p,a)})
console.log(JSON.stringify({runtime:react.version,server:server.version,out}))
"""


def rendering(version):
    base = Path(os.environ.get('LOCALAPPDATA',Path.home()/'.cache'))
    root = base/'llm-from-zero'/'.references'/Path(__file__).stem/version
    keys = ['version','integrity']
    meta = {name:{k:p[k] for k in keys} for name,p in
            read(root/'package-lock.json')['packages'].items() if name}
    for name in ['react','react-dom']:
        assert meta['node_modules/'+name]['version']==version
    run = check_output(['node','-e',JS,str(root)],env=dict(os.environ,NODE_ENV='production'))
    data = json.loads(run)
    assert data['runtime']==data['server']==version
    out = data['out']
    assert {(r['order'],r['async']) for r in out}=={(False,False),(False,True),(True,False),(True,True)}
    for case in out:
        markup = case['markup']
        styles = markup.count('<style ')
        scripts = markup.count('<script ')
        order = case['order'] and version=='19.0.0'
        async_script = case['async'] and version=='19.0.0'
        assert styles==2-int(order) and scripts==2-int(async_script)
        assert ('data-href="library"' in markup)==order
        assert (markup.index('<script ')<markup.index('<main'))==async_script
        case.update(styles=styles,scripts=scripts)
    return dict(packages=meta, cases=out)


if __name__=='__main__':
    batch = MixedBatch(__file__,'handy-ollama-rag-20261214',PRIOR,
                       [1079,*range(1081,1101)],FRAMES,'gif',REPO)
    missing = [i for i in batch.ids if not Path(batch.corpus.media[i]['path']).suffix]
    assert missing==[1089,*range(1091,1098)]
    assert sum(FRAMES.values())==1347
    assert batch.before['by_repository'][REPO]==26
    evidence = dict(extensionless=missing, selection=selection(batch),
                    node=check_output(['node','--version']).decode().strip(),
                    ssr={v:rendering(v) for v in ['17.0.2','19.0.0']},model_calls=0)
    batch.finish_mixed(motion,evidence,26)
