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
const file=process.argv[3]??'research/reading/application-rag-course-candidate.md';
const isFormal=file.startsWith('docs/');
const raw=fs.readFileSync(file), hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p));
const {data,content}=matter(raw.toString('utf8'));
assert.equal(data.id,'course-retrieval-grounded-answers'); assert.equal(data.order,1509);
const catalog=collectPages(),byId=new Map(catalog.map(r=>[r.id,r]));
if(isFormal) {
  assert(byId.has(data.id));
  const candidate=fs.readFileSync('research/reading/application-rag-course-candidate.md','utf8');
  const transformed=candidate.replace(/<!-- 维护状态：[\s\S]*?-->\r?\n\r?\n/,'');
  assert.equal(raw.toString('utf8'),transformed);
  assert.equal(catalog.length,227);
} else assert(!byId.has(data.id));
for(const p of data.prerequisites) assert.equal(byId.get(p.id)?.link,p.link);
for(const id of data.related) assert(byId.has(id),id);
const bodyLinks=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for(const link of bodyLinks) assert(catalog.some(p=>p.link===link),link);
const sections=[...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2,3,4,5,6,7,8]);
assert.equal(data.code,'labs/91-grounded-answers/answers.py'); assert(fs.existsSync(data.code));
assert.equal((content.match(/^```/gm)??[]).length%2,0);
const noCode=content.replace(/```[\s\S]*?```/g,'').replace(/`[^`\n]*`/g,'');
const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const m of formulas) katex.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',displayMode:m[1]!==undefined});
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html=md.render(content), tokens=md.parse(content,{});
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
assert.equal((html.match(/<h1>/g)??[]).length,1);
assert.equal((html.match(/<details>/g)??[]).length,6);
assert.equal((html.match(/<summary>展开完整解答<\/summary>/g)??[]).length,6);
assert.equal((html.match(/<\/details>/g)??[]).length,6);
assert.deepEqual([...content.matchAll(/^### 练习(\d)：/gm)].map(m=>Number(m[1])),[1,2,3,4,5,6]);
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
const probePath='research/results/application-rag-tokenizer-v1.json',probe=read(probePath);
const validation=read('research/application-rag-tokenizer-validation.json');
assert.equal(hash(fs.readFileSync(probePath)),validation.probe.sha256);
assert.equal(hash(fs.readFileSync(probe.input.path)),probe.input.sha256);
assert.equal(hash(fs.readFileSync('research/probe-application-rag-tokenizer.py')),probe.script_sha256);
assert.equal(validation.token_offsets_checked,6702);
assert.equal(probe.model_execution,false); assert.equal(probe.tokenizer_execution,true);
assert.equal(probe.cases.length,9);
const byCase=new Map(probe.cases.map(c=>[c.id,c]));
assert.equal(byCase.get('Q01-main').input_tokens,360);
assert.equal(byCase.get('Q01-main').content_count_sum,343);
assert.equal(byCase.get('Q01-compact-json').input_tokens,304);
assert.equal(byCase.get('long-first-short-second').input_tokens,4286);
assert.equal(probe.cases.filter(c=>!c.decode_reproduces_rendered).length,1);
const fences=tokens.filter(t=>t.type==='fence');
assert(fences.some(t=>t.content.trimEnd()===byCase.get('Q01-main').generation_suffix.trimEnd()));
for(const v of ['360','343','304','4286','1536','2048']) assert(content.includes(v));
const labPath='labs/91-grounded-answers/results/reference-v1/report.json',lab=read(labPath);
const labValidation=read('research/application-rag-lab-validation-v1.json');
assert.equal(hash(fs.readFileSync(labPath)),labValidation.report.sha256);
assert.equal(labValidation.status,'passed'); assert.equal(labValidation.artifacts,171);
assert.equal(lab.counts.requests,22); assert.equal(lab.counts.authored_response_fixtures,51);
assert.equal(lab.counts.invalid_inputs,16); assert.equal(lab.models.forward_calls,0);
assert.equal(lab.counts.response_statuses.needs_support_review,16);
const fixtures=fs.readFileSync('labs/91-grounded-answers/responses.jsonl','utf8').trimEnd().split('\n').map(JSON.parse);
const jsonFences=fences.filter(t=>t.info.trim()==='json');
assert.equal(jsonFences.length,6);
for(const t of jsonFences) {
  const value=JSON.parse(t.content);
  assert(fixtures.some(f=>{try{return JSON.stringify(JSON.parse(f.raw_response))===JSON.stringify(value);}catch{return false;}}));
}
for(const fid of ['F02','F03','F19']) {
  const c=read('labs/91-grounded-answers/results/reference-v1/checks/'+fid+'.json');
  assert.equal(c.status,'needs_support_review'); assert.equal(c.deliverable,false);
}
const repeat=read('labs/91-grounded-answers/results/reference-v1/checks/F20.json').citations[0];
assert.deepEqual(repeat.codepoints,[6,9]); assert.deepEqual(repeat.utf8_text_bytes,[16,23]);
const cross=read('labs/91-grounded-answers/results/reference-v1/checks/F51.json').citations[0];
assert.deepEqual(cross.parts.map(p=>p.raw_bytes??null),[[0,15],null,[16,31]]);
assert.deepEqual(lab.counts.packet_statuses,{
  ready:13,no_visible_evidence:2,retrieval_rejected:1,historical_source:1,
  empty_after_budget:2,base_input_over_budget:2,reserved_role_delimiter:1
});
assert.equal(lab.counts.encoding_calls,63); assert.equal(lab.counts.deliverable_responses,0);
const generation=read('labs/91-grounded-answers/generation-design.json');
assert.deepEqual(generation.request_ids,['R01','R02','R03','R04','R09','R10']);
assert.equal(generation.generation.max_new_tokens,512);
assert.equal(generation.CPU.threads,2); assert.equal(generation.CPU.batch_size,1);
for(const t of fences.filter(t=>t.info.trim()==='powershell')) {
  for(const m of t.content.matchAll(/labs\/91-grounded-answers\/([a-z_-]+\.py|requirements-win-cpu\.lock\.txt)/g))
    assert(fs.existsSync(m[0]),m[0]);
}
const result={allPassed:true,date:'2026-10-06',stage:isFormal?'complete_formal_static':'complete_candidate_static',
 file,bytes:raw.length,sha256:hash(raw),sections,formulas:formulas.length,
 displayFormulas:formulas.filter(m=>m[1]!==undefined).length,tables:(html.match(/<table>/g)??[]).length,
 codeBlocks:tokens.filter(t=>t.type==='fence').length,solutions:6,bodyLinks,
 handEvidence:{path:handPath,sha256:hash(fs.readFileSync(handPath))},
 tokenizerEvidence:{path:probePath,sha256:hash(fs.readFileSync(probePath))},
 labEvidence:{path:labPath,sha256:hash(fs.readFileSync(labPath))},
 scope:'Eight-section candidate metadata/links, actual Markdown/KaTeX, six solutions, saved Lab90 table, authored arithmetic, actual tokenizer and Lab91 replay/ranges/response excerpts plus generation design alignment. Not independent review, new model generation, build/browser or publication.'};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
