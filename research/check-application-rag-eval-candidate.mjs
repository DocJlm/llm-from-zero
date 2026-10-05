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
const file=process.argv[3]??'research/reading/application-rag-eval-course-candidate.md';
const formal=file.startsWith('docs/');
const raw=fs.readFileSync(file),hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p));
const {data,content}=matter(raw.toString('utf8'));
assert.equal(data.id,'course-retrieval-answer-evaluation'); assert.equal(data.order,1510);
const catalog=collectPages(),byId=new Map(catalog.map(p=>[p.id,p]));
assert.equal(byId.has(data.id),formal); assert.equal(catalog.length,formal?228:227);
for(const p of data.prerequisites) assert.equal(byId.get(p.id)?.link,p.link);
for(const id of data.related) assert(byId.has(id));
const bodyLinks=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for(const link of bodyLinks) assert(catalog.some(p=>p.link===link),link);
const sections=[...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2,3,4,5,6,7,8]);
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const m of formulas) katex.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',displayMode:m[1]!==undefined});
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html=md.render(content),tokens=md.parse(content,{});
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
assert.equal((html.match(/<h1>/g)??[]).length,1); assert.equal((html.match(/<details>/g)??[]).length,6);
assert.equal((html.match(/<summary>/g)??[]).length,6);
assert.equal((html.match(/<\/details>/g)??[]).length,6);
assert.deepEqual([...content.matchAll(/^### 练习(\d+)：/gm)].map(m=>Number(m[1])),[1,2,3,4,5,6]);
const handPath='research/results/application-rag-eval-hand-v1.json',hand=read(handPath);
assert(hand.checks.all_passed&&!hand.model_execution&&!hand.tokenizer_execution&&!hand.judge_execution&&!hand.trec_eval_execution);
for(const spec of [hand.input,hand.script]) {
  const bytes=fs.readFileSync(spec.path); assert.equal(hash(bytes),spec.sha256); assert.equal(bytes.length,spec.bytes);
}
assert.deepEqual(hand.checks.status_counts,{scored:7,unjudged_labels:1,duplicate_id_rejected:1,unknown_id_rejected:1});
assert.equal(hand.aggregation.macro.recall.fraction,'5/6');
assert.equal(hand.aggregation.micro_recall.fraction,'3/4');
assert.equal(hand.aggregation.macro.precision.fraction,'1/2');
assert.equal(hand.aggregation.macro.rr.fraction,'3/4');
const h01=hand.cases.find(c=>c.case_id==='H01');
for(const [id,label] of [['H01','D、B、A'],['H09','A、D、B']]) {
  const r=hand.cases.find(c=>c.case_id===id).results.find(r=>r.k===3);
  for(const [mode,name] of [['exp2_minus_one','指数2^r−1'],['linear','线性r']]) {
    const g=r.gain_results[mode];
    const row='| '+id+'：'+label+' | '+name+' | '+[g.dcg,g.idcg,g.ndcg].map(x=>x.toFixed(6)).join(' | ')+' |';
    assert(content.includes(row),row);
  }
}
for(const r of h01.results) {
  const prefix=r.k===6?'仍只有以上四项':r.ranking_prefix.join('、');
  const row='| '+r.k+' | '+prefix+' | '+r.hits+' | '+r.precision.fraction+' | '+r.recall.fraction+' |';
  assert(content.includes(row),row);
}
const packet=read('labs/91-grounded-answers/results/reference-v1/packets/R01.json');
assert.deepEqual(packet.registry.map(r=>r.record_id),['T05','T06','T03']);
for(const r of packet.registry) assert(content.includes('| '+r.id+' | '+r.record_id+' | '+r.text+' |'));
const queries=read('labs/90-fusion-reranking/queries.json');
assert.deepEqual(queries.find(q=>q.id==='Q01').supporting_documents_before_acl,['T01','T05','T10']);
const manifest=read('research/manifests/application-rag-eval-sources.json');
for(const spec of manifest.records) {
  const bytes=fs.readFileSync(spec.path); assert.equal(hash(bytes),spec.sha256); assert.equal(bytes.length,spec.bytes);
}
const labPath='labs/92-rag-evaluation/results/reference-v1/report.json',lab=read(labPath);
assert.equal(hash(fs.readFileSync(labPath)),'ae311530585f115d21b7e1fb180a6b369574ffebf6b7049f415e2482ea53fb39');
assert.equal(lab.response_counts.manually_reviewed,10);
assert.equal(lab.response_counts.manual_accept,7); assert.equal(lab.response_counts.manual_reject,3);
assert(lab.all_invalid_checks_passed&&!lab.model_execution&&!lab.tokenizer_execution&&!lab.automatic_judge);
for(const [cid,qid,meaning,interpretation] of [
  ['C02','Q04','甲组实际梯度系数','数值证据在包内，术语定义排得更前'],
  ['C03','Q03','丙组实际次数','找到了说明未记录次数的原文'],
  ['C04','Q08','番茄切片','返回三项不等于有答案依据']]) {
  const r=lab.case_results.find(c=>c.case_id===cid).ordered_stages.final.find(r=>r.k===3);
  const row='| '+qid+'：'+meaning+' | '+r.ranking_prefix.join('、')+' | '+(r.relevant_ids.join('、')||'无')+' | '+(r.recall.fraction??'null')+' | '+interpretation+' |';
  assert(content.includes(row),row);
}
const controls=read('labs/92-rag-evaluation/control-specs.json').controls.filter(c=>c.case_id==='C01');
for(const c of controls) {
  const ids=c.evidence.map(r=>r.id).join('、')||'空';
  const records=c.evidence.map(r=>r.record_id).join('、')||'空';
  assert(content.includes('| '+c.arm+' | '+records+' | '+ids+' |'));
}
for(const [stage,name] of [['lexical','词法榜'],['dense','稠密榜'],['fusion','融合榜'],['reranked','重排榜前三项'],['final','最终榜前三项']]) {
  const row=lab.aggregation.stages[stage].find(r=>r.k===3);
  const text='| '+name+' | '+['macro_precision','macro_recall','macro_rr','micro_recall'].map(k=>row[k].fraction).join(' | ')+' |';
  assert(content.includes(text),text);
}
for(const r of h01.results) {
  const text='| '+r.k+' | '+r.hits+' | '+r.precision.fraction+' | '+r.recall.fraction+' | '+r.rr.fraction+' |';
  assert(content.includes(text),text);
}
const fences=tokens.filter(t=>t.type==='fence');
assert.deepEqual(fences.map(t=>t.info),['powershell','python','text']);
assert(fences[0].content.includes('labs/92-rag-evaluation/evaluate.py --output results/my-run'));
assert(fences[1].content.includes('report["case_results"]'));
assert.equal(fences[2].content,"['T05', 'T06', 'T03']\n1/3\n1/2\n1\n");
for(const p of ['evaluate.py','test_evaluate.py','README.md','generation-design.json']) assert(fs.existsSync('labs/92-rag-evaluation/'+p));
const design=read('labs/92-rag-evaluation/generation-design.json');
assert.equal(design.base.input_token_limit,1536); assert.equal(design.base.max_new_tokens,512);
assert.equal(design.base.model.revision,'c1899de289a04d12100db370d81485cdf75e47ca');
for(const spec of lab.input_file_hashes.concat(lab.source_file_hashes,lab.artifacts,[lab.implementation])) {
  const b=fs.readFileSync(spec.path); assert.equal(hash(b),spec.sha256); assert.equal(b.length,spec.bytes);
}
const result={allPassed:true,date:'2026-10-06',stage:formal?'full_formal':'full_candidate',file,
  bytes:raw.length,sha256:hash(raw),sections,formulas:formulas.length,
  displayFormulas:formulas.filter(m=>m[1]!==undefined).length,tables:(html.match(/<table>/g)??[]).length,
  codeBlocks:fences.length,solutions:6,bodyLinks,
  sourceIdentitiesChecked:manifest.records.length,
  handEvidence:{path:handPath,sha256:hash(fs.readFileSync(handPath))},
  labEvidence:{path:labPath,sha256:hash(fs.readFileSync(labPath))},
  scope:'Full chapter metadata/links/Markdown/KaTeX/six-solution structure, hand and actual stage/control tables, Lab92 source/artifact bindings and declared generation design. Python reader execution checked separately. Not independent review, browser behaviour, model quality or publication.'};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
