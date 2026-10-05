import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

const output = process.argv[2];
assert(output && !fs.existsSync(output), 'Provide a fresh report path');
const file = 'research/reading/application-sparse-course-candidate.md';
const raw = fs.readFileSync(file);
const {data, content} = matter(raw.toString('utf8'));
const catalog = new Map(collectPages().map(page => [page.id,page]));
assert.equal(data.id, 'course-lexical-retrieval');
assert.equal(data.order, 1506);
assert(!catalog.has(data.id), 'This check does not integrate the unfinished chapter');
for (const item of data.prerequisites) assert.equal(catalog.get(item.id)?.link, item.link);
for (const id of data.related) assert(catalog.has(id));
const sections = [...content.matchAll(/^## (\d+)．/gm)].map(match => Number(match[1]));
assert.deepEqual(sections, [1,2,3]);
const stripped = content.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '');
const formulas = [...stripped.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for (const match of formulas) katex.renderToString(match[1] ?? match[2], {
  strict:'error',throwOnError:true,displayMode:match[1] !== undefined,
});
const md = new MarkdownIt({html:true}).use(plugin, {throwOnError:true,trust:false,transformer:checkMathOutput});
const html = md.render(content);
assert.equal((html.match(/class="katex"/g) ?? []).length, formulas.length);
assert.equal((html.match(/<h1>/g) ?? []).length, 1);
assert.equal((content.match(/^```/gm) ?? []).length % 2, 0);
const fences = md.parse(content, {}).filter(token => token.type === 'fence');
const jsonBlocks = fences.filter(token => token.info === 'json');
assert.equal(jsonBlocks.length, 3);
const [lexicon, spans, postings] = jsonBlocks.map(token => JSON.parse(token.content));
assert.deepEqual(lexicon, ['学习率','参数','更新','次数','初值','说明']);
const coordinateText = 'GPU-2 学习率0.1';
assert.deepEqual(spans.map(row => [row.term,row.start,row.end]), [
  ['gpu',0,3], ['2',4,5], ['学习率',6,9], ['0.1',9,12],
]);
for (const row of spans) assert.equal([...coordinateText].slice(row.start,row.end).join(''), row.surface);
assert.deepEqual(postings, {
  '更新':[{doc_id:'D1',tf:1},{doc_id:'D2',tf:3},{doc_id:'D4',tf:1}],
  '次数':[{doc_id:'D1',tf:1},{doc_id:'D2',tf:1}],
  '学习率':[{doc_id:'D3',tf:1}], '初值':[{doc_id:'D3',tf:1}], '说明':[{doc_id:'D4',tf:3}],
});
const pythonBlocks = fences.filter(token => token.info === 'python');
assert.equal(pythonBlocks.length, 1);
const run = spawnSync(path.resolve('.venv/Scripts/python.exe'), ['-X','utf8','-B','-c',pythonBlocks[0].content],
  {encoding:'utf8',timeout:15000,maxBuffer:1024*1024});
assert.ifError(run.error);
assert.equal(run.status, 0, run.stderr);
assert.equal(run.stderr, '');
const stdout = run.stdout.replace(/\r\n/g, '\n');
const expected = "3 5\n[('D1', 1), ('D2', 1)]\n{'D1': 2, 'D2': 4, 'D3': 2, 'D4': 4} 3.0\n";
assert.equal(stdout, expected);
const shownOutput = fences.find(token => token.info === 'text' && token.content.startsWith('3 5\n'));
assert.equal(shownOutput?.content, stdout);

let checked = 0;
function verifyIdentities(value) {
  if (Array.isArray(value)) {value.forEach(verifyIdentities); return;}
  if (!value || typeof value !== 'object') return;
  if (typeof value.path === 'string' && typeof value.sha256 === 'string') {
    const bytes = fs.readFileSync(value.path);
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), value.sha256, value.path);
    if (value.bytes !== undefined) assert.equal(bytes.length, value.bytes, value.path);
    checked++;
  }
  Object.values(value).forEach(verifyIdentities);
}
verifyIdentities(JSON.parse(fs.readFileSync('research/manifests/application-sparse-iir-basics.json')));
verifyIdentities(JSON.parse(fs.readFileSync('research/reading/application-sparse-iir-basics-ledger.json')));
const report = {
  allPassed:true, date:'2026-10-05',
  scope:'Only draft sections 1-3: metadata, math/Markdown, JSON examples, coordinates, original posting table and one actual pre-tokenized Python counting snippet. No analyzer, Lab88 retrieval, complete chapter, independent review, build or browser claim.',
  file, bytes:raw.length, sha256:crypto.createHash('sha256').update(raw).digest('hex'),
  sections, formulas:formulas.length, displayFormulas:formulas.filter(match => match[1] !== undefined).length,
  tables:(html.match(/<table>/g) ?? []).length, codeBlocks:fences.length, jsonBlocks:jsonBlocks.length,
  pythonSnippet:{exitCode:run.status, stdout, sourceSha256:crypto.createHash('sha256').update(pythonBlocks[0].content).digest('hex')},
  jsonCoordinatesAndPostingsMatched:true, supplementaryIdentityOccurrencesVerified:checked,
};
fs.writeFileSync(output, JSON.stringify(report,null,2)+'\n', {flag:'wx'});
console.log(JSON.stringify(report,null,2));
