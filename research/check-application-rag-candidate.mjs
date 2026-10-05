import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

const out=process.argv[2]; assert(out&&!fs.existsSync(out));
const file='research/reading/application-rag-course-candidate.md';
const raw=fs.readFileSync(file), hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p));
const {data,content}=matter(raw.toString('utf8'));
assert.equal(data.id,'course-retrieval-grounded-answers'); assert.equal(data.order,1509);
const catalog=collectPages(),byId=new Map(catalog.map(r=>[r.id,r]));
assert(!byId.has(data.id));
for(const p of data.prerequisites) assert.equal(byId.get(p.id)?.link,p.link);
for(const id of data.related) assert(byId.has(id),id);
const bodyLinks=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for(const link of bodyLinks) assert(catalog.some(p=>p.link===link),link);
const sections=[...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2]);
assert.equal((content.match(/^```/gm)??[]).length%2,0);
const noCode=content.replace(/```[\s\S]*?```/g,'').replace(/`[^`\n]*`/g,'');
const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const m of formulas) katex.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',displayMode:m[1]!==undefined});
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html=md.render(content), tokens=md.parse(content,{});
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
assert.equal((html.match(/<h1>/g)??[]).length,1);
assert.equal((html.match(/<details>/g)??[]).length,0);
const evidence=read('research/reading/application-rerank-chapter-evidence.json');
assert.equal(hash(fs.readFileSync(evidence.source_report.path)),evidence.source_report.sha256);
for(const [i,row] of evidence.main_projection.final.entries())
  assert(content.includes('| '+(i+1)+' | '+row.doc_id+' | '+row.text+' |'));
const handPath='research/results/application-rag-hand-v1.json',hand=read(handPath);
assert(hand.all_checks_passed&&!hand.model_execution&&!hand.tokenizer_execution);
assert.equal(hash(fs.readFileSync(hand.input.path)),hand.input.sha256);
assert.equal(hash(fs.readFileSync('research/compute-application-rag-hand.py')),hand.script_sha256);
assert.equal(hand.sequence_probability.fraction,'3/25');
assert.equal(hand.token_probability.fraction,'147/625');
assert.deepEqual(hand.prefix_posterior.map(r=>r.fraction),['6/7','1/7']);
assert.deepEqual(hand.retrieval_logit_nll_gradient.map(r=>r.fraction),['1/5','-1/5']);
for(const r of hand.gradient_finite_difference) assert(r.absolute_error<1e-8);
for(const value of ['0.048','0.072','0.12','0.2352','0.56','0.42','3/25','147/625'])
  assert(content.includes(value),value);
const result={allPassed:true,date:'2026-10-06',stage:'first_two_sections_only',
 file,bytes:raw.length,sha256:hash(raw),sections,formulas:formulas.length,
 displayFormulas:formulas.filter(m=>m[1]!==undefined).length,tables:(html.match(/<table>/g)??[]).length,
 codeBlocks:tokens.filter(t=>t.type==='fence').length,solutions:0,bodyLinks,
 handEvidence:{path:handPath,sha256:hash(fs.readFileSync(handPath))},
 scope:'Partial candidate metadata/links, actual Markdown/KaTeX, saved Lab90 opening table and executed authored arithmetic identities. Not a complete chapter, Lab91, independent review, model run, build/browser or publication.'};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
