import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import { katex as plugin } from '@mdit/plugin-katex';
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs';
import { collectPages } from '../docs/.vitepress/content.mjs';

const output = process.argv[2];
if (!output) throw Error('Provide a fresh report path');
const file = 'research/reading/application-index-course-candidate.md';
const raw = fs.readFileSync(file);
const {data, content} = matter(raw.toString('utf8'));
const catalog = new Map(collectPages().map(page=>[page.id,page]));
assert.equal(data.id, 'course-traceable-index');
assert.equal(data.order, 1505);
assert(!catalog.has(data.id));
for (const item of data.prerequisites) assert.equal(catalog.get(item.id)?.link, item.link);
for (const id of data.related) assert(catalog.has(id));
const sections = [...content.matchAll(/^## (\d+)．/gm)].map(match=>Number(match[1]));
assert.deepEqual(sections, [1,2,3]);
const stripped = content.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '');
const formulas = [...stripped.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for (const match of formulas) katex.renderToString(match[1] ?? match[2], {
  strict:'error',throwOnError:true,displayMode:match[1] !== undefined,
});
const md = new MarkdownIt({html:true}).use(plugin, {
  throwOnError:true,trust:false,transformer:checkMathOutput,
});
const html = md.render(content);
assert.equal((html.match(/class="katex"/g) ?? []).length, formulas.length);
assert.equal((html.match(/<h1>/g) ?? []).length, 1);
assert.equal((content.match(/^```/gm) ?? []).length % 2, 0);
const fences = md.parse(content, {}).filter(token=>token.type==='fence');
const jsonBlocks = fences.filter(token=>token.info==='json');
const values = jsonBlocks.map(token=>JSON.parse(token.content));
const schema = fs.readFileSync('research/reading/application-index-location-v1.schema.json');
const embedded = jsonBlocks.filter(token=>JSON.parse(token.content)?.$schema);
assert.equal(embedded.length, 1);
assert(Buffer.from(embedded[0].content).equals(schema));
const examples = JSON.parse(fs.readFileSync('research/reading/application-index-examples/coordinates.json'));
assert.deepEqual(values.find(value=>value?.schema_version==='source-span-v1'), examples.learning_rate_span);
assert.equal(values.find(value=>typeof value==='string'), examples.coordinate_demo.raw_text);
assert.deepEqual(values.find(value=>Array.isArray(value)), examples.coordinate_demo.boundaries);
const textBlocks = fences.filter(token=>token.info==='text');
assert.equal(textBlocks.length, 3);
assert.equal(textBlocks[0].content, examples.sources[0].normalized_text);
assert.equal(textBlocks[1].content, examples.sources[1].normalized_text);
assert.equal(textBlocks[2].content, examples.search_text_example);
const checks = JSON.parse(fs.readFileSync('research/application-index-coordinate-check-v1.json'));
assert(checks.all_passed);
for (const record of checks.files) {
  const current = fs.readFileSync(record.path);
  assert.equal(current.length, record.bytes);
  assert.equal(crypto.createHash('sha256').update(current).digest('hex'), record.sha256);
}
let links = 0;
for (const match of stripped.matchAll(/(?<!!)\]\(([^\s)]+)\)/g)) {
  const href = match[1];
  if (/^(https?:|mailto:|#)/.test(href)) continue;
  const clean = decodeURIComponent(href.split('#')[0].split('?')[0]);
  let target = clean.startsWith('/') ? path.join('docs', clean)
    : path.resolve('docs/zh-cn/course/15-applications', clean);
  if (!path.extname(target)) target += '.md';
  assert(fs.existsSync(target), 'Missing link: '+href);
  links++;
}
const report = {
  allPassed:true,
  scope:'Draft sections 1-3 only: metadata, Markdown/math, internal links, literal schema, actual coordinate objects and all three text views. No full chapter, Lab87 pipeline, site integration, build or browser acceptance.',
  file, bytes:raw.length, sha256:crypto.createHash('sha256').update(raw).digest('hex'),
  sections, formulas:formulas.length, displayFormulas:formulas.filter(match=>match[1] !== undefined).length,
  tables:(html.match(/<table>/g) ?? []).length, codeBlocks:fences.length, jsonBlocks:jsonBlocks.length,
  internalLinks:links, schemaBytesEqual:true, coordinateExamplesEqual:true, textViewsEqual:true,
  existingCoordinateChecksInherited:checks.checks.length,
  invalidNormalizationChecksInherited:checks.invalid_normalization_inputs.length,
};
fs.writeFileSync(output, JSON.stringify(report,null,2)+'\n', {flag:'wx'});
console.log(JSON.stringify(report,null,2));
