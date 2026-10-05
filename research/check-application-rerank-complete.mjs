import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

const out=process.argv[2], formal=process.argv[3]==='formal';
assert(out&&!fs.existsSync(out),'Use a new result path');
const file=formal?'docs/zh-cn/course/15-applications/fusion-and-reranking.md':
  'research/reading/application-rerank-course-candidate.md';
const raw=fs.readFileSync(file), hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p));
const {data,content}=matter(raw.toString('utf8'));
assert.equal(data.id,'course-fusion-and-reranking'); assert.equal(data.order,1508);
assert(fs.existsSync(data.code));
const catalog=collectPages(),byId=new Map(catalog.map(r=>[r.id,r]));
if(formal) assert.equal(byId.get(data.id)?.link,'/zh-cn/course/15-applications/fusion-and-reranking');
else assert(!byId.has(data.id));
for(const p of data.prerequisites) assert.equal(byId.get(p.id)?.link,p.link);
for(const id of data.related) assert(byId.has(id),id);
const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for(const link of links) assert(catalog.some(r=>r.link===link),link);
const sections=[...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2,3,4,5,6,7,8]);
assert(!content.includes('<!-- insert-'));
assert.equal((content.match(/^```/gm)??[]).length%2,0);
const noCode=content.replace(/```[\s\S]*?```/g,'').replace(/`[^`\n]*`/g,'');
assert(!/<s>|<\/s>|<pad>|<mask>/.test(noCode),'Literal model tokens must be code-escaped');
const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const m of formulas) katex.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',displayMode:m[1]!==undefined});
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html=md.render(content),tokens=md.parse(content,{});
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
assert.equal((html.match(/<h1>/g)??[]).length,1);
const details=[...content.matchAll(/<details>\s*<summary>展开完整解答<\/summary>([\s\S]*?)<\/details>/g)];
assert.equal(details.length,6);
for(const d of details) assert(d[1].trim().length>250);
assert.equal((html.match(/<details>/g)??[]).length,6);
assert.equal((html.match(/<\/details>/g)??[]).length,6);
const hand=read('research/results/application-rerank-hand-v1.json'), lines=content.split('\n');
for(const row of hand.rrf.find(r=>r.constant===60).ranking) assert(content.includes(row.decimal.toFixed(6)));
assert.deepEqual(hand.score_unit_scaling.map(r=>r.ranking),[['A','B'],['B','A']]);
for(const row of hand.bce) assert(lines.includes(
  '| '+[row.logit,row.label,...['sigmoid','stable_loss','gradient'].map(k=>row[k].toFixed(6))].join(' | ')+' |'));
const dense=read('research/reading/application-dense-chapter-evidence.json');
assert.equal(hash(fs.readFileSync(dense.source_report.path)),dense.source_report.sha256);
for(const row of dense.main_projection.ranking)
  assert(lines.some(l=>l.startsWith('| ')&&l.includes(row.doc_id)&&l.includes(row.score.toFixed(6))&&l.includes(row.text)));
const evidence=read('research/reading/application-rerank-chapter-evidence.json');
assert.equal(hash(fs.readFileSync(evidence.source_report.path)),evidence.source_report.sha256);
const fences=tokens.filter(t=>t.type==='fence'), jsonBlocks=fences.filter(t=>t.info==='json').map(t=>JSON.parse(t.content));
assert.deepEqual(jsonBlocks,[evidence.truncation_projection,evidence.main_request,evidence.main_projection]);
for(const [i,row] of evidence.q04_projection.final.entries())
  assert(lines.some(l=>l.startsWith('| '+(i+1)+' | '+row.doc_id+' | '+row.logit.toFixed(6))));
for(const row of evidence.depth_comparison.filter(r=>r.query_id==='Q01'))
  assert(lines.includes('| '+[row.variant,row.support_in_pool.join('、'),row.support_in_final.join('、'),row.final.join('、')].join(' | ')+' |'));
const codeFile='research/inspect-application-rerank-saved-pair.py';
const code=fs.readFileSync(codeFile,'utf8').split('\n').slice(1).join('\n').trim();
assert.equal(fences.filter(t=>t.info==='python').length,1);
assert.equal(fences.find(t=>t.info==='python').content.trim(),code);
const material=read('research/application-rerank-chapter-materialization.json');
assert.equal(hash(fs.readFileSync(codeFile)),material.snippet_sha256);
assert.equal(material.returncode,0); assert.equal(material.stderr,'');
assert(fences.some(t=>t.info==='text'&&t.content.trim()===material.stdout.trim()));
const readme=fs.readFileSync('labs/90-fusion-reranking/README.md','utf8');
assert(readme.includes(fences.find(t=>t.info==='powershell').content.trim()));
const lab=read('research/application-rerank-lab-validation-v2.json');
assert.equal(lab.status,'saved_CPU_results_and_source_contracts_checked');
assert.equal(lab.saved_pairs,71); assert.equal(lab.requests,35);
for(const row of lab.post_run_nonruntime_updates)
  assert.equal(hash(fs.readFileSync(row.current.path)),row.current.sha256);
const report=read(evidence.source_report.path),base='labs/90-fusion-reranking/results/reference-v1/';
for(const row of report.artifacts){
  const bytes=fs.readFileSync(base+row.path);
  assert.equal(bytes.length,row.bytes,row.path); assert.equal(hash(bytes),row.sha256,row.path);
}
const run=read('research/application-rerank-run-v1.json');
assert.equal(run.exit_code,0);
for(const row of run.sources.filter(r=>r.path.endsWith('/retrieval.py')||r.path.endsWith('/prepare_model.py')))
  assert.equal(hash(fs.readFileSync(row.path)),row.sha256);
const result={allPassed:true,date:'2026-10-06',stage:formal?'formal_1508':'complete_candidate',
  file,bytes:raw.length,sha256:hash(raw),sections,formulas:formulas.length,
  displayFormulas:formulas.filter(m=>m[1]!==undefined).length,tables:(html.match(/<table>/g)??[]).length,
  codeBlocks:fences.length,jsonProjections:jsonBlocks.length,solutions:details.length,bodyLinks:links,
  labArtifactsChecked:report.artifacts.length,
  scope:'Full chapter structure, actual Markdown/KaTeX, links, saved exact projections, tables and executed read-only snippet; existing CPU artifacts and core identities checked. No new inference/training, independent review, build/browser or publication claim.'};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
