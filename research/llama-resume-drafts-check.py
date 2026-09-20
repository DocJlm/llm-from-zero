"""Execute authored safe Python examples and render draft math without touching docs."""
import contextlib
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--output-dir',type=Path,default=ROOT/'research/reading/llama-resume-drafts-validation')
OUT=parser.parse_args().output_dir.resolve()
if OUT.parent!=(ROOT/'research/reading').resolve() or not OUT.name.startswith('llama-resume-'):
    raise ValueError('output must be a fresh research/reading/llama-resume-* directory')
OUT.mkdir(exist_ok=False)
drafts=ROOT/'research/reading/llama-drafts'
paths=[drafts/'llama-supervision.md',drafts/'llama-routing.md',drafts/'papers/llama-2.md',drafts/'papers/code-llama.md']
expected={'llama-2.md':['0.0 0.313262 -0.268941\n1.0 0.693147 -0.5\n3.0 2.126928 -0.880797\n'],
          'code-llama.md':["['ret', 'urn']\n['return']\n",'sorted_unique\n[1, 2] [2, 1]\nFalse\n']}
executed=[]
for path in paths:
    source=path.read_text(encoding='utf8')
    if path.name not in expected:continue
    blocks=re.findall(r'^```python\n(.*?)^```',source,re.M|re.S)
    assert len(blocks)==len(expected[path.name])
    for i,(block,want) in enumerate(zip(blocks,expected[path.name])):
        capture=io.StringIO()
        with contextlib.redirect_stdout(capture):exec(compile(block,str(path)+f'#block{i+1}','exec'),{})
        assert capture.getvalue()==want,(path,capture.getvalue(),want)
        executed.append({'file':str(path.relative_to(ROOT)),'block':i+1,'stdout':capture.getvalue(),'matches_published_output':True})
numeric={
    'sft_token_average':10/6,'sft_sample_average':(8/4+2/2)/2,
    'human_win_rules':[36/100,36/(36+32),(36+32/2)/100],
    'code_500B_nominal_proportions':[500*p for p in [.85,.08,.07]],
    'lcft_nominal_B_tokens':[2e6*3000/1e9,1e6*11000/1e9],
    'rope_d8_old':[1e4**(-2*i/8) for i in range(4)],
    'rope_d8_new':[1e6**(-2*i/8) for i in range(4)],
    'pass_at_2_from_5_with_2_correct':1-math.comb(3,2)/math.comb(5,2),
}
assert numeric['pass_at_2_from_5_with_2_correct']==.7
js=r'''
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import MarkdownIt from 'markdown-it';
import {katex as plugin} from '@mdit/plugin-katex';
import katex from 'katex';
import matter from 'gray-matter';
import {checkMathOutput} from './docs/.vitepress/math-output.mjs';
const names=JSON.parse(process.argv[1]);
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const planned=new Set(['models/llama-history','models/llama-4','papers/llama-1','papers/llama-2','papers/code-llama','papers/llama-3','labs/llama-supervision','labs/llama-routing'].map(x=>'/zh-cn/'+x));
const results=[];
for(const filename of names){
  const raw=fs.readFileSync(filename,'utf8');const {data,content}=matter(raw);
  const prose=content.replace(/```[\s\S]*?```/g,'').replace(/`[^`]*`/g,'');
  let formulas=0;
  const leftover=prose.replace(/\$\$([\s\S]*?)\$\$|\$([^$\n]+?)\$/g,(_,display,inline)=>{katex.renderToString(display??inline,{displayMode:display!==undefined,throwOnError:true,strict:'error'});formulas++;return '';});
  if(leftover.includes('$'))throw Error('unmatched formula delimiter: '+filename);
  const html=md.render(content);
  const rendered=(html.match(/class="katex"/g)||[]).length;
  if(rendered!==formulas)throw Error(`formula render count ${filename}: ${rendered} != ${formulas}`);
  const answers=(content.match(/<details>/g)||[]).length;
  if(answers!==6||(content.match(/<\/details>/g)||[]).length!==6)throw Error('six complete answers required: '+filename);
  const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(x=>x[1]);
  const pending=[];
  for(const link of links){if(!fs.existsSync(path.join('docs',link+'.md'))&&!fs.existsSync(path.join('docs',link,'index.md'))){if(!planned.has(link))throw Error('unresolved link '+link);pending.push(link);}}
  results.push({file:filename,id:data.id,order:data.order,sha256:crypto.createHash('sha256').update(raw).digest('hex'),formulas,rendered_formulas:rendered,answers,planned_links:[...new Set(pending)]});
}
console.log(JSON.stringify({scope:'actual MarkdownIt plus site KaTeX plugin rendering; no browser/site acceptance',results},null,2));
'''
# Raw JavaScript passed as one subprocess argument; no shell interpolation.
r=subprocess.run(['node','--input-type=module','-e',js,json.dumps([str(p.relative_to(ROOT)).replace('\\','/') for p in paths])],cwd=ROOT,text=True,capture_output=True,encoding='utf8')
(OUT/'render-stdout.txt').write_text(r.stdout,encoding='utf8')
(OUT/'render-stderr.txt').write_text(r.stderr,encoding='utf8')
assert r.returncode==0,r.stderr
result={'python_examples':executed,'numeric_recomputations':numeric,'markdown_render':json.loads(r.stdout),
        'scope':'Three authored safe standard-library examples and static rendering only; no model inference/training, browser or deployment.'}
(OUT/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'python_blocks':len(executed),'render':result['markdown_render']},ensure_ascii=False,indent=2))
