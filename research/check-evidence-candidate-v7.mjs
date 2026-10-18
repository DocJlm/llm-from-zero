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

const filename='research/reading/multimodal-evidence-assistant-course-candidate.md',out='research/evidence-candidate-static-v7.json'
assert.ok(!fs.existsSync(out))
const identity=p=>{const b=fs.readFileSync(p);return {path:p,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const warnings=[],old=console.warn;console.warn=(...xs)=>warnings.push(xs.join(' '))
const report={passed:false,scope:'candidate sections1-8 and six worked exercises; component tags only, no full site acceptance'}
try{
  const {data,content}=matter(fs.readFileSync(filename,'utf8'))
  const pages=collectPages(),ids=new Set(pages.map(p=>p.id))
  assert.equal(pages.length,251);assert.ok(!ids.has(data.id));assert.equal(data.order,1618)
  for(const id of data.related)assert.ok(ids.has(id),id)
  for(const p of data.prerequisites)assert.ok(ids.has(p.id),p.id)
  assert.equal(data.sources.length,10)
  assert.equal((content.match(/<EvidenceNotebookLab mode=/g)||[]).length,6)
  for(const label of ['练习一','练习二','练习三','练习四','练习五','练习六'])assert.ok(content.includes(label))
  const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
  const tokens=md.parse(content,{}),html=md.render(content)
  const stripped=content.replace(/^~~~[^\n]*\n[\s\S]*?^~~~\s*$/gm,'')
  const formulas=[...stripped.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
  for(const m of formulas)KaTeX.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',trust:false,displayMode:m[1]!==undefined})
  assert.equal((html.match(/class="katex"/g)||[]).length,formulas.length)
  const counts=[1,2,3].map(n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length)
  assert.deepEqual(counts,[1,8,94])
  const images=[...content.matchAll(/!\[[^\]]*\]\(([^)]+)\)/g)].map(m=>path.resolve(path.dirname(filename),m[1]))
  assert.equal(images.length,4);images.forEach(p=>assert.ok(fs.existsSync(p)))
  const links=[...content.matchAll(/(?<!!)\[[^\]]+\]\((\/zh-cn\/[^)#]+)\)/g)].map(m=>m[1])
  links.forEach(p=>assert.ok(fs.existsSync('docs'+p+'.md'),p))
  const blocks=tokens.filter(t=>t.type==='fence'&&t.info==='json')
  assert.equal(blocks.length,4);blocks.forEach(t=>JSON.parse(t.content))
  const local=[...content.matchAll(/(?<!!)\[[^\]]+\]\((\.\.\/[^)#]+)\)/g)].map(m=>path.resolve(path.dirname(filename),m[1]));local.forEach(p=>assert.ok(fs.existsSync(p),p))
  assert.equal(warnings.length,0)
  Object.assign(report,{passed:true,candidate:identity(filename),headings:counts,math:formulas.length,display_math:formulas.filter(m=>m[1]!==undefined).length,sources:10,images:images.map(p=>identity(path.relative(process.cwd(),p).replaceAll('\\','/'))),links,warnings,formal_content_pages:244,formal_navigation_pages:7})
}catch(error){report.error=String(error);report.warnings=warnings}
finally{console.warn=old;fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));if(!report.passed)process.exitCode=1}
