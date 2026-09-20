// Checks only this assigned draft bundle; no shared catalog/build mutations.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import katex from 'katex';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const draftSpecs = [
  ['model', 'models', 'model-kimi-k2', 111],
  ['paper', 'papers', 'paper-kimi-k2', 113],
  ['lab', 'labs', 'lab-kimi-k2', 113],
];
const walk = dir => fs.readdirSync(dir, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]);
const hash = text => crypto.createHash('sha256').update(text).digest('hex');
const known = new Map();
for (const file of walk(path.join(root, 'docs/zh-cn')).filter(p => p.endsWith('.md'))) {
  const { data } = matter(fs.readFileSync(file, 'utf8'));
  if (data.id) known.set(data.id, '/' + path.relative(path.join(root, 'docs'), file).split(path.sep).join('/').replace(/\.md$/, ''));
}
const virtual = new Set();
for (const [name, directory, id] of draftSpecs) {
  const link = `/zh-cn/${directory}/kimi-k2`;
  known.set(id, link);
  virtual.add(link);
  const linearFile = path.join(root, `research/reading/kimi-linear-drafts/${name}.md`);
  const linearId = matter(fs.readFileSync(linearFile, 'utf8')).data.id;
  known.set(linearId, `/zh-cn/${directory}/kimi-linear`);
  virtual.add(`/zh-cn/${directory}/kimi-linear`);
}

// KaTeX accepts bare letters such as operatorname{...}; lexical detection catches that typo.
const missingSlash = /(?<!\\)\b(?:operatorname|mathbb|mathrm|mathcal|mathbf|mathit|text|frac|sqrt|begin|end|widetilde|overline|underbrace)\s*\{/g;
const rows = [];
for (const [name, directory, id, order] of draftSpecs) {
  const relative = `research/reading/kimi-k2-drafts/${name}.md`;
  const source = fs.readFileSync(path.join(root, relative), 'utf8');
  const { data, content } = matter(source);
  if (data.id !== id || data.order !== order) throw new Error(`Incorrect ID/order: ${relative}`);
  if ((content.match(/<details>/g) || []).length !== 6 || (content.match(/<\/details>/g) || []).length !== 6 || (content.match(/<summary>展开解答<\/summary>/g) || []).length !== 6) throw new Error(`Expected six folded answers: ${relative}`);
  for (const related of data.related || []) if (!known.has(related)) throw new Error(`Unknown ID: ${related}`);
  for (const prerequisite of data.prerequisites || []) {
    if (!known.has(prerequisite.id)) throw new Error(`Unknown prerequisite: ${prerequisite.id}`);
    if (known.get(prerequisite.id) !== prerequisite.link) throw new Error(`ID/path mismatch: ${prerequisite.id}`);
  }
  const destinations = [...content.matchAll(/\]\(([^)]+)\)/g)].map(m => m[1]);
  destinations.push(...(data.prerequisites || []).map(p => p.link));
  for (const link of destinations) {
    if (/^(https?:|#)/.test(link)) continue;
    const clean = link.split('#')[0];
    const resolved = clean.startsWith('/') ? clean : path.posix.normalize(`/zh-cn/${directory}/${clean}`);
    if (virtual.has(resolved)) continue;
    if (!fs.existsSync(path.join(root, 'docs', `${resolved}.md`))) throw new Error(`Missing link ${link} -> ${resolved}`);
  }
  let mathCount = 0;
  function checkMath(formula, displayMode) {
    missingSlash.lastIndex = 0;
    const match = missingSlash.exec(formula);
    if (match) throw new Error(`Possible missing backslash in ${relative}: ${match[0]}`);
    katex.renderToString(formula.trim(), { displayMode, throwOnError: true, strict: 'error' });
    mathCount++;
  }
  let prose = content.replace(/```[\s\S]*?```/g, '');
  prose = prose.replace(/\$\$([\s\S]*?)\$\$/g, (_, formula) => { checkMath(formula, true); return ''; });
  for (const [, formula] of prose.matchAll(/(?<!\\)\$([^\n$]+)(?<!\\)\$/g)) checkMath(formula, false);
  rows.push({ path: relative, intendedPath: `docs/zh-cn/${directory}/kimi-k2.md`, id, order, exercises: 6, mathExpressions: mathCount, bytes: Buffer.byteLength(source), sha256: hash(source) });
}
const result = {
  scope: 'Assigned drafts only: metadata, known IDs with actual prerequisite paths, intended relative links, six folded answers, KaTeX and missing-backslash lexical checks. No shared catalog/build or rendered/browser/mobile review.',
  pages: rows, allPassed: true,
};
fs.writeFileSync(path.join(root, 'research/reading/kimi-k2-topic-static-check.json'), JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify(result, null, 2));
