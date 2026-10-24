import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import katex from 'katex';
const dir=path.dirname(fileURLToPath(import.meta.url));
const rows=[];
for(const name of fs.readdirSync(path.join(dir,'candidates')).filter(x=>x.endsWith('.md')).sort()){
  const content=fs.readFileSync(path.join(dir,'candidates',name),'utf8');
  for(const match of content.matchAll(/\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$/g)){
    const formula=(match[1]??match[2]).trim();
    const html=katex.renderToString(formula,{displayMode:match[1]!==undefined,throwOnError:true,strict:'ignore'});
    rows.push({file:name,formula,display:match[1]!==undefined,rendered_bytes:Buffer.byteLength(html)});
  }
}
const result={passed:true,scope:'KaTeX syntax render only; no formal site or browser acceptance',formulas:rows.length,display:rows.filter(r=>r.display).length,rows};
fs.writeFileSync(path.join(dir,'formula-check.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify({passed:true,formulas:result.formulas,display:result.display}));
