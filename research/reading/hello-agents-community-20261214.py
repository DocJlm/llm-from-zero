"""Run tiny offline flowchart cases against the locked JS library and Python helpers."""
import base64
import importlib
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile
import textwrap
import xml.etree.ElementTree as ET

import hello_agents_sources as refs
import systems_detached_media as cache
import systems_media_evidence as media
from systems_mixed_batch import MixedBatch

PRIOR = 'c5c96c41c3083bdd13c95ea59c0028ffab6c3ffacbfb7d9ae0755643d7558fd4'
BASE = 'Co-creation-projects/usernamedadad-AutoFlow/'
ROOT = cache.cache_root()/'.references'/'hello-agents-community-20261214'
HERE = Path(__file__).resolve()
REVIEW = HERE.parents[1]/'first-edition-review'
JS = r"""async page=>{
  const args=__ARGS__
  await page.route('**/*', r=>r.abort())
  await page.addScriptTag({path:args.path})
  return await page.evaluate(async cases=>{
    const mermaid=window.mermaid
    __CONFIG__
    __DIRECTION__
    initMermaid()
    const outcomes=[]
    for (const [id,code] of Object.entries(cases)){
      const preview=applyDirectionToCode(code,"LR")
      let parsed=false,rendered=false,nodes=null,edges=null
      try{
        await mermaid.parse(preview)
        parsed=true
      }catch{}
      try{
        const result=await mermaid.render('chart'+outcomes.length,preview)
        const doc=new DOMParser().parseFromString(result.svg,'image/svg+xml')
        rendered=doc.documentElement.tagName==='svg'&&!doc.querySelector('parsererror')
        nodes=doc.querySelectorAll('g.node').length
        edges=doc.querySelectorAll('path.flowchart-link').length
      }catch{}
      outcomes.push({id,parsed,rendered,nodes,edges})
    }
    return {outcomes}
  },args.cases)
}"""


def files(corpus):
    def get(rel,sha=None):
        path = BASE+rel
        r = corpus.documents[refs.REPO,path]
        if r['reading_status']=='unrecorded':
            raw = media.verified(r)
        else:
            raw = corpus.document(refs.REPO,path)
        if sha:
            assert media.digest(raw)==sha
        return raw.decode('utf8')
    src = 'backend/app/'
    utils = get(src+'agents/mermaid/code_utils.py','7fcb0f85041969726f71fbad69a39d51fa671fda63451e27ea3e1f3bffc03daf')
    plan = get(src+'services/plan_converter.py','e60598173deb3732d143b4db5bb759715de82964943108fbff3465aed971278c')
    validator = get(src+'tools/mermaid_validator_tool.py','3636823e625bab84cf7ff4e6082ca7c99d9f6721090d5dc2abb92e53233c4acc')
    pipeline = get(src+'agents/mermaid/pipeline.py')
    assert 'min(settings.validator_max_retries, 1)' in pipeline
    svc = get(src+'agents/mermaid_agent_service.py')
    assert svc.index('prune_complexity(raw_code')<svc.index('apply_direction(extracted')<svc.index('pipeline.post_validate')
    app = get('frontend/src/App.jsx','c2492f38c5951bad9c167da348d3701686626d8a3b9cf1bf58d20a229b0636ec')
    config = get('frontend/src/services/mermaid.js')
    assert 'const result = await renderMermaid(code)' in app and 'mermaid.render(id, code)' in config
    locked = json.loads(get('frontend/package-lock.json'))['packages']['node_modules/mermaid']
    assert locked['version']=='11.13.0'
    env = {}
    exec(compile(utils+plan,'local-pure-functions','exec'),env)
    parts = validator.splitlines()
    exec('\n'.join(parts[8:22])+'\n'+textwrap.dedent('\n'.join(parts[63:102])),env)
    return env,locked,app,config


def cases(env):
    output = {}
    approved = {}
    for name,source in [('three','alpha -> beta -> gamma'),('empty',' '),('arrows',' ->  -> '),
                        ('two_lines','alpha -> beta\ngamma'),('repeat','one -> one')]:
        output[name] = env['PlanConverter'].to_mermaid(source)
    chart = 'flowchart TD\n'+'\n'.join(f'N{i} --> N{i+1}' for i in range(12))
    fence = chr(96)*3
    for name,mode,raw in [
        ('complete','standard',chart),('short','inspire',chart),
        ('unfinished','standard','flowchart TD\nA --> B\nB -->'),
        ('bare','standard','flowchart TD\nA'),
        ('fences','standard',f'{fence}mermaid\nflowchart TD\nA --> B\n{fence}\n{fence}mermaid\nflowchart TD\nA --> C\nC --> D\n{fence}'),
        ('unclosed','standard','flowchart TD\nA[begin] --> B[finish'),
        ('simple','standard','graph TB\nA --> B')]:
        code = env['extract_mermaid'](raw)
        code = env['prune_complexity'](code,mode)
        code = env['apply_direction'](code,'TD')
        normalized = env['_normalize'](None,code)
        valid,_ = env['_validate_structure'](None,normalized)
        output[name] = normalized
        approved[name] = valid
    assert output['complete'].count('-->')==12 and output['short'].count('-->')==11
    assert output['arrows']=='flowchart TD\n'
    return output,approved


def browser(locked,app,config,inputs,cli):
    package = ROOT/'mermaid-11.13.0.tgz'
    actual = base64.b64encode(hashlib.sha512(package.read_bytes()).digest()).decode()
    assert locked['integrity']=='sha512-'+actual
    with tarfile.open(package) as tar:
        code = tar.extractfile('package/dist/mermaid.min.js').read()
    assert media.digest(code)=='3e2002bf333907fae7c1d6860bbc78f5da417bc70b64f3d2268581ba0ba8b96a'
    source = ROOT/'locked-mermaid.js'
    if not source.exists():
        source.write_bytes(code)
    assert source.read_bytes()==code
    args = dict(path=source.as_posix(),cases=inputs)
    body = JS.replace('__ARGS__',json.dumps(args))
    body = body.replace('__DIRECTION__','\n'.join(app.splitlines()[77:99]))
    body = body.replace('__CONFIG__','\n'.join(config.splitlines()[2:25]).replace('export function','function'))
    runner = ROOT/'test-fixed-charts.js'
    runner.write_bytes(body.encode())
    sys.path.insert(0,str(REVIEW))
    results = importlib.import_module('kimi-sparse').exercise(cli,runner)
    return results['outcomes']


def inspect(i,raw):
    if i==2238:
        icon = media.picture(raw)
        assert icon['encoding']=='ICO' and icon['size']==[32,32]
        return icon
    doc = ET.fromstring(raw)
    names = [item.attrib['id'] for item in doc.iter('{http://www.w3.org/2000/svg}symbol')]
    assert len(names)==(6 if i==2216 else 0)
    return dict(symbols=names,viewBox=doc.get('viewBox'),paths=len(list(doc.iter('{http://www.w3.org/2000/svg}path'))))


def main():
    from os import environ
    if 'PLAYWRIGHT_CLI_JS' in environ:
        cli = Path(environ['PLAYWRIGHT_CLI_JS'])
    else:
        root = cache.cache_root().parent/'npm-cache'/'_npx'
        cli = next(iter(sorted(root.glob('*/node_modules/@playwright/cli/playwright-cli.js'))))
    icons = [2215,2216,2218,2219,2238,2239,2240,2241]
    images = set(range(2194,2246))-{2208}-set(icons)
    b = MixedBatch(HERE,'hello-agents-town-20261214',PRIOR,images,icons,'extra',refs.REPO)
    env,locked,app,config = files(b.corpus)
    inputs,first = cases(env)
    outputs = browser(locked,app,config,inputs,cli)
    assert len(outputs)==len(inputs)==12
    expected = [(3,2),(1,0),(0,0),(2,1),(2,1),(13,12),(12,11),None,(1,0),(2,1),None,(2,1)]
    for k,row,count in zip(inputs,outputs,expected,strict=True):
        assert row['id']==k
        assert row['parsed']==row['rendered']==(count is not None)
        if count is not None:
            assert (row['nodes'],row['edges'])==count
        row.update(input_sha256=media.digest(inputs[k].encode()),first_validation=first.get(k))
    assert [x['id'] for x in outputs if x['id'] in first and x['rendered']!=first[x['id']]]==['unfinished','bare']
    front = b.corpus.documents[refs.REPO,BASE+'frontend/src/App.jsx']
    report = dict(mermaid=locked['version'],integrity=locked['integrity'],charts=outputs,
                  app=dict(path=front['path'],blob=front['blob_sha'],sha256=media.digest(media.verified(front)),
                           sections=[[76,102],[151,188],[193,261]]),
                  cli=media.digest(cli.read_bytes()),runner=media.digest((REVIEW/'kimi-sparse.py').read_bytes()),
                  helpers={m.__name__:refs.provenance(m) for m in [refs,cache]})
    b.finish_mixed(inspect,report,expected_unique=49)


if __name__=='__main__':
    with cache.detached(),refs.linked():
        main()
