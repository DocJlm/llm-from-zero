// Draft-only checks. Does not build the shared catalog or site.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import katex from 'katex';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const drafts = [
  ['model', 'models', 'model-kimi-linear', 110],
  ['paper', 'papers', 'paper-kimi-linear', 112],
  ['lab', 'labs', 'lab-kimi-linear', 112],
];
function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]);
}
const known = new Set(walk(path.join(root, 'docs/zh-cn')).filter(p => p.endsWith('.md')).map(p => matter(fs.readFileSync(p, 'utf8')).data.id).filter(Boolean));
for (const [, , id] of drafts) known.add(id);
const virtualPaths = new Set(drafts.map(([, kind]) => `/zh-cn/${kind}/kimi-linear`));
const rows = [];
for (const [name, directory, id, order] of drafts) {
  const relative = `research/reading/kimi-linear-drafts/${name}.md`;
  const text = fs.readFileSync(path.join(root, relative), 'utf8');
  const { data, content } = matter(text);
  if (data.id !== id || data.order !== order) throw new Error(`Bad metadata: ${name}`);
  if (content.match(/<details>/g)?.length !== 6 || content.match(/<\/details>/g)?.length !== 6) throw new Error(`Expected six folded exercises: ${name}`);
  for (const related of data.related || []) if (!known.has(related)) throw new Error(`Unknown related ID ${related}`);
  for (const prerequisite of data.prerequisites || []) if (!known.has(prerequisite.id)) throw new Error(`Unknown prerequisite ${prerequisite.id}`);
  const destinations = [...content.matchAll(/\]\(([^)]+)\)/g)].map(m => m[1]);
  destinations.push(...(data.prerequisites || []).map(p => p.link));
  for (const link of destinations) {
    if (/^(https?:|#)/.test(link)) continue;
    const clean = link.split('#')[0];
    const resolved = clean.startsWith('/') ? clean : path.posix.normalize(`/zh-cn/${directory}/${clean}`);
    if (virtualPaths.has(resolved)) continue;
    if (!fs.existsSync(path.join(root, 'docs', `${resolved}.md`))) throw new Error(`Missing intended site link ${link} -> ${resolved}`);
  }
  let mathCount = 0;
  let prose = content.replace(/```[\s\S]*?```/g, '');
  prose = prose.replace(/\$\$([\s\S]*?)\$\$/g, (_, formula) => {
    katex.renderToString(formula.trim(), { displayMode: true, throwOnError: true, strict: 'error' });
    mathCount += 1;
    return '';
  });
  for (const [, formula] of prose.matchAll(/(?<!\\)\$([^\n$]+)(?<!\\)\$/g)) {
    katex.renderToString(formula, { displayMode: false, throwOnError: true, strict: 'error' });
    mathCount += 1;
  }
  rows.push({ path: relative, intendedPath: `docs/zh-cn/${directory}/kimi-linear.md`, id, order, exercises: 6, mathExpressions: mathCount, bytes: Buffer.byteLength(text), sha256: crypto.createHash('sha256').update(text).digest('hex') });
}
const result = { scope: 'Draft frontmatter/IDs/links/exercises and KaTeX parse only; no shared catalog/build or browser/mobile QA.', pages: rows, allPassed: true };
fs.writeFileSync(path.join(root, 'research/reading/kimi-linear-topic-static-check.json'), JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify(result, null, 2));
