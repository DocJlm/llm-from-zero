"""Bounded checks of Llama 4/Herd authored drafts; no model inference or site mutation."""
import argparse
import ast
import contextlib
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--output-dir', type=Path, default=ROOT/'research/reading/llama-final-validation-v1')
OUT = parser.parse_args().output_dir.resolve()
if OUT.parent != (ROOT/'research/reading').resolve() or not OUT.name.startswith('llama-final-'):
    raise ValueError('output must be a fresh research/reading/llama-final-* directory')
OUT.mkdir(exist_ok=False)
drafts = ROOT/'research/reading/llama-drafts'
paths = [drafts/'models/llama-4.md', drafts/'papers/llama-3.md']
executed = []
for path in paths:
    blocks = re.findall(r'^```python\n(.*?)^```', path.read_text(encoding='utf8'), re.M | re.S)
    assert len(blocks) == (1 if path.name == 'llama-4.md' else 0)
    for i, block in enumerate(blocks):
        capture = io.StringIO()
        with contextlib.redirect_stdout(capture):
            exec(compile(block, str(path)+f'#block{i+1}', 'exec'), {})
        assert capture.getvalue() == '输入门：0.731059\n输出门：1.761594\n'
        executed.append({'file': str(path.relative_to(ROOT)), 'block': i+1,
                         'stdout': capture.getvalue(), 'matches_published_output': True})

sigmoid = lambda x: 1/(1+math.exp(-x))
counterexamples = []
for d, experts, h, k in [(2, 3, 2, 1), (2, 6, 1, 1)]:
    router, all_experts, chosen = d*experts, 3*experts*d*h, 3*k*d*h
    counterexamples.append({'shape': [d, experts, h, k], 'resident': router+all_experts,
                            'used': router+chosen, 'two_byte_weight_bytes': 2*(router+all_experts)})
assert [(c['resident'], c['used']) for c in counterexamples] == [(42, 18), (48, 18)]
numeric = {
    'router_scores': [1*1.1 + (-.4)*(-.3), 1*(-.5)+(-.4)*.8, 1*.2+(-.4)*(-.4)],
    'selected_sigmoid': sigmoid(1.22),
    'parameter_counterexamples': counterexamples,
    'Scout_BF16_GiB': 109e9*2/2**30,
    'Scout_ideal_INT4_GiB': 109e9*.5/2**30,
    'Maverick_BF16_GiB': 400e9*2/2**30,
    'Maverick_ideal_INT4_GiB': 400e9*.5/2**30,
    'query_multiplier_default_boundary': [1+.1*math.log(1+(p+1)//8192) for p in [8190, 8191]],
    'query_multiplier_F4_exercise': [1+.1*math.log(1+(p+1)//4) for p in [2, 3, 6, 7]],
    'block_visible_positions_C3': {q: [k for k in range(q+1) if k//3 == q//3] for q in [2, 3, 4]},
    'cumulative_NLL': (90*1+10*3)/100,
    'KV_8B_128Ki_tokens_bytes': 2*32*131072*8*128*2,
    'long_context_token_share': .0011*38135.6/846.1,
    'fourfold_compute_token_factor': 4**.537,
    'fourfold_compute_parameter_factor_6PN': 4**.463,
    'parallel_GPU_count': 8*16*16*8,
    'global_long_token_batch': 8*16*131072,
    'global_short_token_batch': 128*16*8192,
    'wrong_extra_CP_token_batch': 8*16*131072*16,
    'DPO_log_odds_improvement': math.log((.3/.1)/(.4/.3)),
    'DPO_beta_point1_losses_with_equal_reference_odds': [-math.log(sigmoid(.1*math.log(a/b))) for a,b in [(.4,.3),(.3,.1)]],
    'chosen_NLL_change': -math.log(.3)+math.log(.4),
}
assert numeric['KV_8B_128Ki_tokens_bytes'] == 16*2**30
assert round(numeric['long_context_token_share']*100, 2) == 4.96
assert numeric['parallel_GPU_count'] == 16384
assert numeric['global_long_token_batch'] == numeric['global_short_token_batch'] == 16777216
assert math.isclose(numeric['fourfold_compute_token_factor']*numeric['fourfold_compute_parameter_factor_6PN'], 4)
assert numeric['DPO_beta_point1_losses_with_equal_reference_odds'][1] < numeric['DPO_beta_point1_losses_with_equal_reference_odds'][0]
assert numeric['chosen_NLL_change'] > 0

# Execute only the already read, pure tensor-rearrangement function from the fixed source.
# Do not import the whole upstream model, initialize CUDA or load checkpoints.
import torch
source_path = ROOT/'.references/llama-family/repos/llama-models/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/vision/embedding.py'
source = source_path.read_text(encoding='utf8')
fn = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == 'pixel_shuffle_op')
scope = {}
exec(compile(ast.Module(body=[fn], type_ignores=[]), str(source_path), 'exec'), scope)
before = torch.arange(32, dtype=torch.float64).reshape(1, 4, 4, 2)
after = scope['pixel_shuffle_op'](before, .5)
assert list(after.shape) == [1, 2, 2, 8]
assert torch.equal(before.flatten().sort().values, after.flatten().sort().values)
pixel_shuffle = {'source': str(source_path.relative_to(ROOT)), 'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
                 'actual_executed_lines': [fn.lineno, fn.end_lineno], 'before_shape': list(before.shape),
                 'after_shape': list(after.shape), 'same_32_elements': True, 'after': after.tolist(),
                 'scope': 'Only AST-extracted fixed pure function on CPU; no vision encoder/model inference.'}

source_symbols = {}
fixed_root = source_path.parents[1]
for relative, expected in {
    'moe.py': ['MoE.forward', 'Experts.forward', 'Experts.batched_swiglu'],
    'model.py': ['Transformer.forward', 'TransformerBlock.forward'],
    'vision/embedding.py': ['PixelShuffleMLP', 'VisionEmbeddings', 'pixel_shuffle_op'],
}.items():
    file = fixed_root/relative
    tree = ast.parse(file.read_text(encoding='utf8'))
    found = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            found[node.name] = [node.lineno, node.end_lineno]
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, ast.FunctionDef):
                        found[node.name+'.'+method.name] = [method.lineno, method.end_lineno]
    assert set(expected) <= set(found), (relative, expected, found)
    source_symbols[relative] = {symbol: found[symbol] for symbol in expected}

js = r'''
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
  for(const prereq of data.prerequisites??[])if(prereq.link)links.push(prereq.link);
  const pending=[];
  for(const link of links){if(!fs.existsSync(path.join('docs',link+'.md'))&&!fs.existsSync(path.join('docs',link,'index.md'))){if(!planned.has(link))throw Error('unresolved link '+link);pending.push(link);}}
  const sourceLinks=[...raw.matchAll(/https:\/\/github\.com\/meta-llama\/llama-models\/(blob|tree)\/0e0b8c519242d5833d8c11bffc1232b77ad7f301\/([^\s)]+)/g)].map(x=>x[2]);
  for(const link of sourceLinks)if(!fs.existsSync(path.join('.references/llama-family/repos/llama-models/0e0b8c519242d5833d8c11bffc1232b77ad7f301',link)))throw Error('missing fixed source '+link);
  results.push({file:filename,id:data.id,order:data.order,bytes:Buffer.byteLength(raw),sha256:crypto.createHash('sha256').update(raw).digest('hex'),formulas,rendered_formulas:rendered,answers,planned_links:[...new Set(pending)],fixed_source_links:[...new Set(sourceLinks)]});
}
console.log(JSON.stringify({scope:'actual MarkdownIt plus site KaTeX plugin rendering; no browser/site acceptance',results},null,2));
'''
r = subprocess.run(['node', '--input-type=module', '-e', js, json.dumps([str(p.relative_to(ROOT)).replace('\\','/') for p in paths])],
                   cwd=ROOT, text=True, capture_output=True, encoding='utf8')
(OUT/'render-stdout.txt').write_text(r.stdout, encoding='utf8')
(OUT/'render-stderr.txt').write_text(r.stderr, encoding='utf8')
assert r.returncode == 0, r.stderr
result = {'python': sys.version, 'torch': torch.__version__, 'python_examples': executed,
          'numeric_recomputations': numeric, 'fixed_pixel_shuffle_check': pixel_shuffle,
          'cited_source_symbol_ranges': source_symbols,
          'markdown_render': json.loads(r.stdout),
          'scope': 'One authored standard-library example; listed arithmetic; one fixed pure pixel-shuffle function on CPU; static Markdown/math/link checks. No full model inference/training, site build/browser or deployment.'}
(OUT/'validation.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
print(json.dumps({'python_blocks': len(executed), 'pixel_shuffle_pass': True, 'render': result['markdown_render']}, ensure_ascii=False, indent=2))
