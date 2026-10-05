import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

const output = process.argv[2];
assert(output && !fs.existsSync(output), 'Provide a fresh report path');
const file = 'research/reading/application-dense-course-candidate.md';
const raw = fs.readFileSync(file);
const {data,content} = matter(raw.toString('utf8'));
const catalog = collectPages();
const byId = new Map(catalog.map(p=>[p.id,p]));
assert.equal(data.id,'course-retrieval-vectors');
assert.equal(data.order,1507);
assert(!byId.has(data.id), 'Unfinished draft must not already be integrated');
for (const prerequisite of data.prerequisites) assert.equal(byId.get(prerequisite.id)?.link,prerequisite.link);
for (const id of data.related) assert(byId.has(id),id);
const sections = [...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2,3]);
assert.equal((content.match(/^```/gm)??[]).length%2,0);
const noCode = content.replace(/```[\s\S]*?```/g,'').replace(/`[^`\n]*`/g,'');
const formulas = [...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for (const match of formulas) katex.renderToString(match[1]??match[2],{
  strict:'error',throwOnError:true,displayMode:match[1]!==undefined,
});
const md = new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html = md.render(content);
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
assert.equal((html.match(/<h1>/g)??[]).length,1);
const bodyLinks = [...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for (const link of bodyLinks) assert(catalog.some(p=>p.link===link),link);
const geometry = JSON.parse(fs.readFileSync('research/results/application-dense-geometry-v1.json'));
const tokenizer = JSON.parse(fs.readFileSync('research/results/application-dense-tokenizer-v2.json'));
assert(geometry.checks_passed && tokenizer.structural_checks_passed);
assert.equal(tokenizer.annotation_revision,2);
assert(content.includes(geometry.rows.find(r=>r.id==='B').cosine.toFixed(10)));
assert(content.includes(geometry.rows.find(r=>r.id==='B').unit_l2_squared.toFixed(10)));
const ascii = tokenizer.comparison;
assert(content.includes(JSON.stringify(ascii.raw_ids).replaceAll(',',', ')));
assert(content.includes(JSON.stringify(ascii.strip_lower_ids).replaceAll(',',', ')));
const longDoc = tokenizer.observations.find(r=>r.id==='document-over-limit');
const longQuery = tokenizer.observations.find(r=>r.id==='query-over-limit');
assert.deepEqual([longDoc.full_token_count,longDoc.kept_token_count,longDoc.overflow.length],[514,512,2]);
assert.deepEqual([longQuery.full_token_count,longQuery.kept_token_count,longQuery.overflow.length],[533,512,21]);
assert(content.includes('| 直接作为资料 | 514 | 512 | 510 |'));
assert(content.includes('| 前面加固定查询指令 | 533 | 512 | 491 |'));
for(const [report,source] of [[geometry,'research/application-dense-geometry-probe.py'],
  [tokenizer,'research/application-dense-tokenizer-probe.py']]){
  const expected = report.script_sha256??report.script.sha256;
  assert.equal(crypto.createHash('sha256').update(fs.readFileSync(source)).digest('hex'),expected);
  assert.equal(crypto.createHash('sha256').update(fs.readFileSync(report.input.path)).digest('hex'),report.input.sha256);
}
const report = {
  allPassed:true,date:'2026-10-06',
  scope:'Only draft1-3 metadata/math/Markdown/internal links and selected numeric excerpts against actual geometry/tokenizer outputs. No complete chapter, independent review, model forward, site build or browser claim.',
  file,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),
  sections,formulas:formulas.length,displayFormulas:formulas.filter(m=>m[1]!==undefined).length,
  tables:(html.match(/<table>/g)??[]).length,codeBlocks:md.parse(content,{}).filter(t=>t.type==='fence').length,
  bodyLinksChecked:bodyLinks,illustrativePythonSnippetExecuted:false,
};
fs.writeFileSync(output,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report,null,2));
