import fs from 'node:fs';
import path from 'node:path';
import matter from 'gray-matter';
import katex from 'katex';
import assert from 'node:assert/strict';

const root = process.cwd();
const entries = [
  ['model', 'models', 105], ['paper', 'papers', 105], ['lab', 'labs', 107],
].map(([kind, directory, order]) => ({
  kind, order, id: `${kind}-mimo-v2-flash`,
  draft: `research/reading/mimo-v2-drafts/${kind}-mimo-v2-flash.md`,
  destination: `docs/zh-cn/${directory}/mimo-v2-flash.md`,
}));
const planned = new Set(entries.map(e => path.resolve(root, e.destination)));
const results = [];
for (const entry of entries) {
  const filename = fs.existsSync(entry.destination) ? entry.destination : entry.draft;
  const raw = fs.readFileSync(filename, 'utf8');
  const { data, content } = matter(raw);
  assert.equal(data.id, entry.id);
  assert.equal(data.kind, entry.kind);
  assert.equal(data.order, entry.order);
  assert.equal((content.match(/^::: details /gm) || []).length, 6);
  assert.equal((content.match(/^:::$/gm) || []).length, 6);
  assert(!/[\u200b-\u200f\ufeff]/u.test(raw), 'unexpected invisible text');
  const withoutCode = content.replace(/```[\s\S]*?```/g, '');
  const blocks = [...withoutCode.matchAll(/\$\$([\s\S]*?)\$\$/g)];
  for (const match of blocks) katex.renderToString(match[1], { displayMode: true, throwOnError: true, strict: 'error' });
  const inlineText = withoutCode.replace(/\$\$[\s\S]*?\$\$/g, '');
  const inline = [...inlineText.matchAll(/\$([^$\n]+)\$/g)];
  for (const match of inline) katex.renderToString(match[1], { throwOnError: true, strict: 'error' });
  assert.equal((withoutCode.match(/\$/g)||[]).length, 4*blocks.length + 2*inline.length, 'unpaired dollar delimiter');
  const links = [...content.matchAll(/\]\(([^)]+)\)/g)].map(m => m[1]);
  links.push(...data.prerequisites.map(p => p.link));
  for (const link of links) {
    if (/^https?:|^#/u.test(link)) continue;
    const pathname = link.split('#')[0];
    const base = pathname.startsWith('/') ? path.resolve(root, 'docs', '.'+pathname) : path.resolve(root, path.dirname(entry.destination), pathname);
    const possible = [base, base+'.md', path.join(base,'index.md')];
    assert(possible.some(p => planned.has(p) || (fs.existsSync(p) && fs.statSync(p).isFile())), `missing link ${entry.id}: ${link}`);
  }
  results.push({id:data.id, source:filename, characters:content.length, exercises:6, math_blocks:blocks.length, inline_math:inline.length, checked_links:links.length});
}
console.log(JSON.stringify({scope:'three assigned pages only; no catalog/build/browser changes', pages:results}, null, 2));
