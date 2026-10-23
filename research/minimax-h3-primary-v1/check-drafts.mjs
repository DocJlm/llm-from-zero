import fs from 'node:fs'
import crypto from 'node:crypto'
import katex from 'katex'
const root='research/minimax-h3-primary-v1',results=[]
for(const [name,answers]of [['model-candidate.md',6],['experiment-design.md',0]]){
 const text=fs.readFileSync(`${root}/${name}`,'utf8'),sections=[...text.matchAll(/^## /gm)].length,details=[...text.matchAll(/<details>/g)].length,formulas=[...text.matchAll(/\$\$\s*\n([\s\S]*?)\n\$\$/g)].map(x=>x[1])
 if(sections!==8||details!==answers)throw new Error('draft structure '+name)
 for(const f of formulas)katex.renderToString(f,{throwOnError:true,strict:'error',displayMode:true})
 results.push({path:`${root}/${name}`,sections,answers:details,display_formulas:formulas.length,bytes:Buffer.byteLength(text),sha256:crypto.createHash('sha256').update(text).digest('hex')})
}
fs.writeFileSync(`${root}/draft-check.json`,JSON.stringify({passed:true,rendered_formulas:results.reduce((n,x)=>n+x.display_formulas,0),scope:'Candidate structure and strict KaTeX; no site build or browser integration performed',files:results},null,2)+'\n')
console.log(JSON.stringify({passed:true,files:results.length,rendered_formulas:2}))
