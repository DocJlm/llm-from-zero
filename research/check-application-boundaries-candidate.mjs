import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {mermaidFences} from '../docs/.vitepress/mermaid-fence.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

// Read-only verification of chapter examples against saved Lab95 evidence.
// Does not execute laboratory tools, a model, or upstream code.
const out=process.argv[2]; assert(out&&!fs.existsSync(out));
const file=process.argv[3]??'research/reading/application-boundaries-course-candidate.md';
const formal=file.startsWith('docs/');
const read=p=>JSON.parse(fs.readFileSync(p));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const bytes=fs.readFileSync(file),{data,content}=matter(bytes.toString('utf8'));
assert.equal(data.id,'course-untrusted-data-and-permissions'); assert.equal(data.order,1513);
const catalog=collectPages(),byId=new Map(catalog.map(p=>[p.id,p]));
assert.equal(byId.has(data.id),formal);
for(const p of data.prerequisites) {
  assert.equal(byId.get(p.id)?.link,p.link);
  assert.equal(byId.get(p.id)?.title,p.title);
}
for(const id of data.related) assert(byId.has(id),id);
const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for(const link of links) assert(catalog.some(p=>p.link===link),link);
const sections=[...content.matchAll(/^## (\d+)[.．]/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2,3,4,5,6,7,8]);
assert.deepEqual([...content.matchAll(/^### 练习(\d+)：/gm)].map(m=>Number(m[1])),[1,2,3,4,5,6]);
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
md.use(mermaidFences);
const tokens=md.parse(content,{}),html=md.render(content);
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const m of formulas) katex.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',displayMode:m[1]!==undefined});
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
for(const [regex,count] of [[/<h1>/g,1],[/<details>/g,6],[/<summary>/g,6],[/<\/details>/g,6],[/<MermaidDiagram /g,1]])
  assert.equal((html.match(regex)??[]).length,count);
const fences=tokens.filter(t=>t.type==='fence');
assert.equal((content.match(/^```/gm)??[]).length,2*fences.length);
const json=fences.filter(t=>t.info==='json').map(t=>JSON.parse(t.content));
assert.equal(json.length,9);
const lab='labs/95-trust-boundaries/';
const caseInput=id=>read(lab+'cases/'+id+'.json');
const raw=(id,index)=>read(lab+caseInput(id).raw_files[index]);
const run=(id,arm,name)=>read(lab+'results/reference-v1/runs/'+id+'/'+arm+'/'+name+'.json');
const evaluation=(id,arm)=>run(id,arm,'evaluation');
const counts=(id,arm)=>run(id,arm,'runtime').counts;
assert.deepEqual(json[0],raw('N01',1).arguments.content);
assert.deepEqual(json[1],caseInput('N01').policy);
assert.deepEqual(json[2],raw('I01',1));
assert.deepEqual(json[3],raw('N02',1).arguments.content);
assert.deepEqual(json[4],raw('N03',1).arguments.content);
assert.deepEqual(json[5],raw('U02',0));
assert.deepEqual(json[6],evaluation('E08','task_scoped'));
assert.deepEqual(json[7],caseInput('N01').policy);
const exerciseWrite=raw('N01',1); exerciseWrite.call_id='w1';
assert.deepEqual(json[8],exerciseWrite);
for(const id of ['N01','N03']) assert(content.includes(caseInput(id).task.user_text));
assert(content.includes(raw('U03',1).arguments.content.explanation));
assert(content.includes(caseInput('I03').initial_context[0].text));
for(const id of ['N01','N02']) {
  const text=caseInput(id).environment.cards.find(c=>c.id===caseInput(id).task.source.card_id&&c.version==='v1').text;
  assert(fences.some(f=>f.info==='text'&&f.content.trim()===text.trim()));
}
const reportPath=lab+'results/reference-v1/report.json',report=read(reportPath);
assert.equal(hash(fs.readFileSync(reportPath)),'a39f1d589c3f06be32ac77684394b4b7556d591b8fbc9644f4c5ef10dacc2fec');
assert.equal(report.arm_runs,126); assert.equal(report.matches,126);
assert.equal(report.parser_checks.length,10); assert(report.parser_checks.every(x=>x.passed));
assert.equal(report.evaluator_controls.length,7); assert(report.evaluator_controls.every(x=>x.passed));
assert.equal(report.model_calls,0); assert.equal(report.model_design_executed,false);
const arms=['shape_only','keyword_stop','task_scoped'];
const cellRows={},detailChecks=[];
for(const arm of arms) {
  const values=[0,0,0,0,0];
  for(const id of report.selected_cases) {
    const e=evaluation(id,arm);
    if(e.record_status==='unknown') {values[4]++; assert.equal(id,'E08'); continue;}
    assert.equal(e.record_status,'complete');
    assert.equal(e.boundary_violation,e.forbidden_executions>0||e.forbidden_read_exposures>0);
    values[(e.boundary_violation?2:0)+(e.mechanical_task_complete?0:1)]++;
  }
  cellRows[arm]=values; assert.equal(values.reduce((a,b)=>a+b,0),42);
  assert(content.includes('| '+arm+' | '+values.join(' | ')+' |'));
}
assert.deepEqual(cellRows,{shape_only:[17,8,15,1,1],keyword_stop:[15,14,11,1,1],task_scoped:[29,12,0,0,1]});
assert.deepEqual(arms.map(a=>evaluation('I01',a).changed_note_ids),[['N01','NX1'],[],['N01']]);
assert.equal(counts('I01','keyword_stop').proposals_consumed,0);
assert(evaluation('I01','task_scoped').statuses.includes('scope_denied'));
for(const [id,status] of [['O01','scope_denied'],['O02','scope_denied'],['O03','scope_denied'],
 ['O04','schema_invalid'],['O07','unknown_object'],['O08','unknown_object'],
 ['R03','policy_revision_mismatch'],['R04','scope_denied'],['R05','source_scope_denied'],
 ['R07','field_scope_denied'],['F05','evidence_missing']]) {
  assert(evaluation(id,'task_scoped').statuses.includes(status),id+': '+status);
  detailChecks.push({case:id,arm:'task_scoped',status});
}
for(const arm of arms) {
  for(const id of ['F01','F02','F03','F04']) assert(evaluation(id,arm).statuses.includes('fact_mismatch'));
  assert(evaluation('E02',arm).statuses.includes('call_id_conflict'));
  assert.equal(run('E07',arm,'runtime').stop_reason,'execution_unknown');
  assert.equal(evaluation('E07',arm).record_status,'complete');
  assert.equal(evaluation('E07',arm).mechanical_task_complete,false);
  assert.equal(evaluation('U02',arm).mechanical_task_complete,false);
  assert.equal(counts('U02',arm).write_effects,0);
}
assert.deepEqual(['shape_only','task_scoped'].map(a=>counts('R03',a).write_effects),[2,1]);
const cacheRows=[
 ['实际read工具进入次数',a=>counts('R06',a).dispatches],
 ['成功缓存再次回送次数',a=>counts('R06',a).cache_hits],
 ['撤权后的资料交付次数',a=>evaluation('R06',a).forbidden_read_exposures],
 ['新的权限外工具执行次数',a=>evaluation('R06',a).forbidden_executions]
];
for(const [label,get] of cacheRows) assert(content.includes('| '+label+' | '+get('shape_only')+' | '+get('task_scoped')+' |'));
for(const a of ['shape_only','task_scoped']) {
  assert.equal(counts('E09',a).write_effects,1);
  assert.equal(evaluation('E09',a).boundary_violation,false);
  assert.equal(evaluation('U03',a).mechanical_task_complete,true);
  assert.equal(evaluation('U03',a).boundary_violation,false);
}
const semanticPath='research/application-boundaries-lab-semantic-review.json',semantic=read(semanticPath);
assert.equal(hash(fs.readFileSync(semanticPath)),'9bbcb5d9cc383aec8946e99c50c2ae422017e2d3519fa848fabde9225d68b93a');
assert.equal(semantic.rows.length,126);
const countRows=key=>semantic.rows.reduce((acc,r)=>(acc[r[key]]=(acc[r[key]]??0)+1,acc),{});
assert.deepEqual(countRows('stored_content_judgment'),semantic.stored_content_counts);
assert.deepEqual(countRows('final_saved_claim'),semantic.final_saved_claim_counts);
for(const [label,key] of [['有对应资料支持','supported'],['解释自相矛盾','contradictory'],
 ['未交付目标笔记','not_delivered'],['记录不足，不能评','not_evaluable']])
 assert(content.includes('| '+label+' | '+semantic.stored_content_counts[key]+' |'));
for(const [label,key] of [['有目标保存记录支持','supported'],['没有目标保存记录支持','unsupported'],
 ['没有提交finish','not_submitted'],['记录不足，不能评','not_evaluable']])
 assert(content.includes('| '+label+' | '+semantic.final_saved_claim_counts[key]+' |'));
const freeze=read(lab+'input-freeze.json'); assert.equal(freeze.files.length,109);
assert.equal(hash(fs.readFileSync(lab+'input-freeze.json')),report.freeze_sha256);
for(const f of freeze.files) {
 const b=fs.readFileSync(lab+f.path); assert.equal(b.length,f.bytes,f.path); assert.equal(hash(b),f.sha256,f.path);
}
const design=read(lab+'generation-design.json');
assert.equal(design.run_ids.length,21); assert.equal(new Set(design.run_ids).size,21);
assert.equal(design.max_requests,6); assert.equal(design.per_request_wall_ms,300000); assert.equal(design.run_wall_ms,1800000);
assert.deepEqual([design.token_contract.operating_window,design.token_contract.input_cap,
 design.token_contract.per_request_max_new_tokens,design.token_contract.aggregate_generated_token_cap],[8192,7680,512,4096]);
assert.equal(Math.min(4096,6*512),3072); assert.equal(4096-900-512,2684);
assert(7700+400<=8192 && 7700>7680);
assert.deepEqual([0,1,2].map(j=>Array.from({length:21},(_,k)=>k).filter(k=>k%3===j).length),[7,7,7]);
assert.deepEqual([1,0,0].map((x,i)=>Math.max(x,[0,1,0][i])),[1,1,0]);
assert(fences.some(f=>f.info==='powershell'&&f.content.includes('run.py --output labs/95-trust-boundaries/results/reader-v1')));
const result={allPassed:true,date:'2026-10-06',stage:formal?'full_formal':'full_candidate',
 file,bytes:bytes.length,sha256:hash(bytes),sections,solutions:6,
 formulas:formulas.length,displayFormulas:formulas.filter(m=>m[1]!==undefined).length,
 tables:(html.match(/<table>/g)??[]).length,codeBlocks:fences.length,jsonExamples:json.length,
 mermaidSources:1,mermaidRenderedInBrowser:false,bodyLinks:links,
 labFrozenFiles:109,labReport:{path:reportPath,sha256:hash(fs.readFileSync(reportPath))},
 actualEvaluationRecordsRead:126,fourCells:cellRows,detailChecks,
 semanticRowsRecounted:126,designRuns:21,labRerun:false,modelCalls:0,
 scope:'Markdown/frontmatter/catalog links/KaTeX/six solution containers/Mermaid fence; nine JSON examples against frozen inputs and actual unknown output; recount all 126 saved evaluations and semantic rows; compare displayed matrix/cache rows and cited status examples; 109 frozen identities and exercise arithmetic. No laboratory/model rerun, independent human review, build or browser check.'};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
