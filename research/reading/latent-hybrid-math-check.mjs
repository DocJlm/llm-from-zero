import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const require = createRequire(import.meta.url);
const katex = require('katex');
const here = path.dirname(fileURLToPath(import.meta.url));
const results = [];
for (const name of ['latent-attention.md', 'hybrid-attention.md']) {
  const source = fs.readFileSync(path.join(here, 'latent-hybrid-drafts', name), 'utf8');
  const prose = source.replace(/^---[\s\S]*?\n---\n/, '').replace(/```[\s\S]*?```/g, '').replace(/`[^`]*`/g, '');
  let count = 0;
  const leftover = prose.replace(/\$\$([\s\S]*?)\$\$|\$([^$\n]+?)\$/g, (_, display, inline) => {
    katex.renderToString(display ?? inline, {displayMode: display !== undefined, throwOnError: true, strict: 'error'});
    count++;
    return '';
  });
  if (leftover.includes('$')) throw new Error(`unmatched dollar delimiter: ${name}`);
  results.push({page: name, formulas: count});
}
console.log(JSON.stringify({status: 'passed', results, scope: 'Static KaTeX parsing only, not browser/visual verification'}, null, 2));
