import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'

const out='research/tinystories-intake-v1/static-v1'
assert.ok(!fs.existsSync(out))
fs.mkdirSync(out)
fs.copyFileSync(import.meta.filename,`${out}/check-tinystories-candidates-v1.mjs`)
const candidates=['research/tinystories-intake-v1/paper-candidate.md','research/tinystories-intake-v1/model-candidate.md']
const files=[...candidates,'labs/125-tinystories-audit/README.md','labs/125-tinystories-audit/RESEARCH-DESIGN-V1.md','research/reading/tinystories-primary-v1.md']
const pages=collectPages(), byId=new Map(pages.map(p=>[p.id,p]))
const currentIds=new Set(byId.keys()),plannedIds=[]
const warnings=[],priorWarn=console.warn
console.warn=(...args)=>warnings.push(args.join(' '))
let result
try {
  assert.equal(pages.length,273)
  for (const file of candidates) {
    const {data}=matter(fs.readFileSync(file,'utf8'))
    assert.ok(!byId.has(data.id))
    byId.set(data.id,{...data,draft:true,file})
    plannedIds.push(data.id)
    assert.ok(fs.existsSync(data.code))
    assert.ok(!pages.some(p=>p.kind===data.kind && p.order===data.order))
  }
  const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
  const rows=[]
  for (const file of files) {
    const raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8'))
    const html=md.render(content),tokens=md.parse(content,{})
    const links=[]
    const walk=items=>{for(const t of items){if(t.type==='link_open'){const href=t.attrGet('href');if(href&&!/^(https?:|mailto:|#)/.test(href))links.push(href)}if(t.children)walk(t.children)}}
    walk(tokens)
    const resolved=[]
    for (const link of links) {
      const plain=decodeURIComponent(link.split('#')[0])
      let target=plain.startsWith('/zh-cn/')?path.resolve('docs'+plain):path.resolve(path.dirname(file),plain)
      if(!path.extname(target))target+='.md'
      assert.ok(fs.existsSync(target),`${file} -> ${link}`)
      resolved.push({link,path:path.relative(process.cwd(),target).replaceAll('\\','/')})
    }
    const clean=content.replace(/^```[^\n]*\n[\s\S]*?^```\s*$/gm,'')
    const formulas=[...clean.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
    for(const f of formulas)KaTeX.renderToString(f[1]??f[2],{throwOnError:true,strict:'error',trust:false,displayMode:f[1]!==undefined})
    assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
    const headings=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag===`h${n}`).length
    const answers=(html.match(/<details>/g)??[]).length
    const draftRelated=[]
    if(candidates.includes(file)){
      assert.equal(headings(1),1)
      assert.equal(headings(2),file.includes('paper-')?8:7)
      assert.equal(answers,6)
      for(const item of data.prerequisites)assert.equal(byId.get(item.id)?.link,item.link)
      for(const id of data.related){assert.ok(byId.has(id),id);if(!currentIds.has(id))draftRelated.push(id)}
    }
    fs.writeFileSync(`${out}/${path.basename(file,'.md')}.html`,html,{flag:'wx'})
    rows.push({file,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),
      h1:headings(1),h2:headings(2),answers,formulas:formulas.length,local_links:resolved,draft_related_ids:draftRelated})
  }
  assert.deepEqual(warnings,[])
  result={passed:true,scope:'same-author draft Markdown/strict KaTeX, metadata and existing local target checks; no formal-route/build/browser acceptance',
    current_catalog:273,formal_content:266,navigation:7,draft_ids:plannedIds,rows,warnings,
    remaining_integration:['convert model draft relative paper link to formal route','add Lab125 formal page and reader package','add reciprocal relevant links','reader-facing interactive examples and full site/browser checks']}
}catch(error){result={passed:false,error:String(error),stack:error.stack,warnings}}
console.warn=priorWarn
fs.writeFileSync(`${out}/report.json`,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(result,null,2))
if(!result.passed)process.exitCode=1
