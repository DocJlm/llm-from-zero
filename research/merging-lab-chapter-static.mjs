import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import MarkdownIt from 'markdown-it';
import {katex as plugin} from '@mdit/plugin-katex';
import katex from 'katex';
import matter from 'gray-matter';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const relative = 'research/reading/merging-drafts/combining-adapted-models.md';
const raw = fs.readFileSync(path.join(root, relative), 'utf8');
const {content, data} = matter(raw);
const prose = content.replace(/```[\s\S]*?```/g, '').replace(/`[^`]*`/g, '');
const formulas = [];
const rest = prose.replace(/\$\$([\s\S]*?)\$\$|\$([^$\n]+?)\$/g, (_, display, inline) => {
  const tex = display ?? inline;
  katex.renderToString(tex, {displayMode:display !== undefined, throwOnError:true, strict:'error'});
  formulas.push({tex, display:display !== undefined});
  return '';
});
if (rest.includes('$')) throw Error('Unmatched dollar delimiters');
const md = new MarkdownIt({html:true}).use(plugin, {throwOnError:true, trust:false, transformer:checkMathOutput});
const rendered = md.render(content);
const renderedCount = (rendered.match(/class="katex"/g) || []).length;
if (renderedCount !== formulas.length) throw Error(`Rendered ${renderedCount} != authored ${formulas.length}`);
const details = (content.match(/<details>/g) || []).length;
const answers = (content.match(/<summary>展开解答<\/summary>/g) || []).length;
const closed = (content.match(/<\/details>/g) || []).length;
const exercises = [...content.matchAll(/^### 练习([1-6])：/gm)].map(m => m[1]);
if (details !== 6 || answers !== 6 || closed !== 6 || exercises.join('') !== '123456') throw Error('Exercise markup mismatch');
if (data.id !== 'course-combining-adapted-models' || data.order !== 1009) throw Error('Frontmatter mismatch');
const links = [...new Set([...raw.matchAll(/(?:link: |\]\()\/zh-cn\/([^\s)]+)/g)].map(m => m[1]))];
for (const link of links) if (!fs.existsSync(path.join(root, 'docs/zh-cn', link + '.md'))) throw Error('Missing local prerequisite: ' + link);
if (!fs.existsSync(path.join(root, data.code))) throw Error('Missing Lab code');
const sha = file => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const result = {
  status:'passed', chapter:relative, chapter_sha256:sha(path.join(root, relative)),
  script_sha256:sha(fileURLToPath(import.meta.url)),
  math_expressions:formulas.length, display_math:formulas.filter(m => m.display).length,
  inline_math:formulas.filter(m => !m.display).length, actual_markdown_rendered:renderedCount,
  exercises:exercises.length, answers, local_links:links, code:data.code,
  scope:'Actual MarkdownIt rendering with the site KaTeX plugin and transformer; prerequisite/code paths and six answer blocks. No browser, mobile layout, full VitePress build or deployment acceptance.'
};
if (process.argv.length !== 4 || process.argv[2] !== '--output') throw Error('Use --output NEW_FILE');
fs.writeFileSync(process.argv[3], JSON.stringify(result, null, 2) + '\n', {flag:'wx'});
console.log(JSON.stringify(result));
