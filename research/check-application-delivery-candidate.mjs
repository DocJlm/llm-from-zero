import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {mermaidFences} from '../docs/.vitepress/mermaid-fence.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

const out=process.argv[2]; assert(out&&!fs.existsSync(out));
const file=process.argv[3]??'research/reading/application-delivery-course-candidate.md';
const bytes=fs.readFileSync(file),{data,content}=matter(bytes.toString('utf8'));
const read=p=>JSON.parse(fs.readFileSync(p));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const identity=p=>({path:p,bytes:fs.statSync(p).size,sha256:hash(fs.readFileSync(p))});
assert.equal(data.id,'course-delivering-a-debuggable-assistant');assert.equal(data.order,1514);
const pages=collectPages(),ids=new Map(pages.map(p=>[p.id,p]));
assert.equal(ids.has(data.id),file.startsWith('docs/'));
for(const p of data.prerequisites){assert.equal(ids.get(p.id)?.link,p.link);assert.equal(ids.get(p.id)?.title,p.title);}
for(const id of data.related)assert(ids.has(id),id);
assert(fs.existsSync(data.code));
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput}).use(mermaidFences);
const tokens=md.parse(content,{}),html=md.render(content),fences=tokens.filter(t=>t.type==='fence');
const flat=tokens.flatMap(t=>[t,...(t.children??[])]);
const math=flat.filter(t=>t.type.startsWith('math_'));
assert.equal((html.match(/class="katex"/g)??[]).length,math.length);
assert.equal((content.match(/^```/gm)??[]).length,2*fences.length);
assert.deepEqual([...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1])),[1,2,3,4,5,6,7,8]);
assert.deepEqual([...content.matchAll(/^### 练习(\d+)：/gm)].map(m=>Number(m[1])),[1,2,3,4,5,6]);
assert.equal((content.match(/^::: details /gm)??[]).length,6);
assert.equal((content.match(/^:::$/gm)??[]).length,6);
assert.equal(fences.filter(t=>t.info==='mermaid').length,1);
const links=flat.filter(t=>t.type==='link_open').map(t=>t.attrGet('href'));
for(const link of links.filter(x=>x.startsWith('./'))){const resolved=path.posix.normalize('/zh-cn/course/15-applications/'+link);assert(pages.some(p=>p.link===resolved),link);}
const lab='labs/96-assistant-delivery/';
const corpus=read(lab+'src/llm_study_assistant/data/course-pack.json');
assert.equal(corpus.documents.length,14);
assert(content.includes(corpus.documents.find(d=>d.doc_id==='receipt-ack').text.split('\n\n')[0]));
const example=JSON.parse(fences.find(t=>t.info==='json').content);
const claim=example.claims[0];assert.equal(claim.citations[0].evidence_id,'missing-and-zero:r1:c0');
assert(corpus.documents.find(d=>d.doc_id==='missing-and-zero').text.split('\n\n')[0].includes(claim.citations[0].quote));
const fixture=read(lab+'src/llm_study_assistant/data/replay-fixtures.json').fixtures.find(f=>f.fixture_id==='receipt-duplicate-key');
const raw=fences.find(t=>t.info==='text'&&t.content.startsWith('{"answer_type"')).content.trimEnd();
assert.equal(Buffer.byteLength(raw),81);assert.equal(hash(Buffer.from(raw)),fixture.raw_sha256);
const design=read(lab+'model-design.json');assert.equal(design.run_ids.length,32);assert.equal(design.planned_generation_requests,24);
assert.equal(design.cases.reduce((n,c)=>n+c.expected_generation_requests,0),6);
assert.equal(design.calls_executed,0);assert.equal(design.profiles.length,4);
assert.equal(70+90+30,190);assert.equal(70+90+30-50,140);assert.equal(180-140,40);
const acceptPath='research/application-delivery-installed-product-acceptance-v1.json';
const accept=read(acceptPath);assert.equal(accept.author_product_steps_passed,8);
for(const entry of [...accept.adopted_archives,accept.validation])assert.deepEqual(identity(entry.path),entry);
const cancel=read(lab+'results/installed-browser-v2/UI-cancelled.json');
// The JSON has application snapshots; recurse only to locate observed fields,
// never reconstruct a model response or treat this as a new execution.
const objects=[];function walk(v){if(v&&typeof v==='object'){objects.push(v);for(const c of Object.values(v))walk(c);}}walk(cancel);
assert(objects.some(x=>x.status==='cancelled'&&x.transport_state==='submitted_unknown'&&x.server_cleanup==='unknown'));
assert(objects.some(x=>x.role==='generation_response'&&x.byte_count===4&&x.complete===false));
fs.writeFileSync(out,JSON.stringify({passed:true,date:'2026-10-06',file:identity(file),sections:8,solutions:6,
  tables:tokens.filter(t=>t.type==='table_open').length,code_blocks:fences.length,formulas:math.length,
  display_formulas:math.filter(t=>t.type==='math_block').length,mermaid_sources:1,
  mermaid_browser_rendered:false,details_browser_rendered:false,body_links:links,
  schema_example:'separate Python check required',duplicate_key_bytes:81,model_positions:32,planned_generations:24,
  observed_cancellation:identity(lab+'results/installed-browser-v2/UI-cancelled.json'),acceptance:identity(acceptPath),
  model_calls:0,independent_review:false,site_build:false},null,2)+'\n');
console.log(JSON.stringify({passed:true,out,bytes:bytes.length,formulas:math.length,code_blocks:fences.length}));
