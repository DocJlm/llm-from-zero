import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

const out=process.argv[2];
assert(out&&!fs.existsSync(out),'Use a new result path');
const file='research/reading/application-rerank-course-candidate.md';
const raw=fs.readFileSync(file),hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const {data,content}=matter(raw.toString('utf8'));
assert.equal(data.id,'course-fusion-and-reranking');assert.equal(data.order,1508);
const catalog=collectPages(),byId=new Map(catalog.map(r=>[r.id,r]));
assert(!byId.has(data.id));
for(const p of data.prerequisites) assert.equal(byId.get(p.id)?.link,p.link);
for(const id of data.related) assert(byId.has(id));
const sections=[...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2,3]);
assert.equal((content.match(/^```/gm)??[]).length%2,0);
const noCode=content.replace(/```[\s\S]*?```/g,'').replace(/`[^`\n]*`/g,'');
const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const m of formulas) katex.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',displayMode:m[1]!==undefined});
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html=md.render(content),tokens=md.parse(content,{});
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
assert.equal((html.match(/<h1>/g)??[]).length,1);
assert.equal((content.match(/<details>/g)??[]).length,0);
const hand=JSON.parse(fs.readFileSync('research/results/application-rerank-hand-v1.json'));
for(const row of hand.rrf.find(r=>r.constant===60).ranking) assert(content.includes(row.decimal.toFixed(6)));
assert.deepEqual(hand.score_unit_scaling.map(r=>r.ranking),[['A','B'],['B','A']]);
const evidence=JSON.parse(fs.readFileSync('research/reading/application-dense-chapter-evidence.json'));
assert.equal(hash(fs.readFileSync(evidence.source_report.path)),evidence.source_report.sha256);
const lines=content.split('\n');
for(const row of evidence.main_projection.ranking){
  assert(lines.some(line=>line.startsWith('| ')&&line.includes(row.doc_id)&&line.includes(row.score.toFixed(6))&&line.includes(row.text)));
}
assert.equal((8-0)/(10-0),0.8);
const result={allPassed:true,date:'2026-10-06',stage:'first_three_sections_only',
  file,bytes:raw.length,sha256:hash(raw),sections,formulas:formulas.length,
  displayFormulas:formulas.filter(m=>m[1]!==undefined).length,tables:(html.match(/<table>/g)??[]).length,
  codeBlocks:tokens.filter(t=>t.type==='fence').length,
  scope:'Draft1-3 metadata, Markdown/KaTeX, existing Lab89 opening table and frozen hand arithmetic. No complete chapter, Lab90, independent review, build/browser or new model claim.'};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
