import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import {katex as plugin} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
import {collectPages} from '../docs/.vitepress/content.mjs'
const out='research/small-lm-project-formal-static-v1.json';assert.ok(!fs.existsSync(out))
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex')
const source='research/reading/small-lm-project-course-candidate.md'
const candidate=fs.readFileSync(source)
assert.equal(sha(candidate),'041d607e8598987d684b75bd9700e2584c78dada4f09630c2f90beab2f6bfbe8')
const old=matter(candidate.toString('utf8'))
const pages=collectPages(),byId=new Map(pages.map(p=>[p.id,p]))
assert.equal(pages.length,267)
const warnings=[],oldWarn=console.warn;console.warn=(...args)=>warnings.push(args.join(' '))
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput})
const checked=[]
for(const [file,kind] of [
 ['docs/zh-cn/course/17-independent-research/small-language-model-project.md','course'],
 ['docs/zh-cn/labs/small-lm-project.md','lab']]){
  const raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8'))
  const tokens=md.parse(content,{}),html=md.render(content),h=n=>tokens.filter(t=>t.type==='heading_open'&&t.tag==='h'+n).length
  const noFences=content.replace(/^~~~[^\n]*\n[\s\S]*?^~~~\s*$/gm,'')
  const formulas=[...noFences.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
  for(const f of formulas)KaTeX.renderToString(f[1]??f[2],{throwOnError:true,strict:'error',trust:false,displayMode:f[1]!==undefined})
  assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length)
  for(const p of data.prerequisites)assert.equal(p.link,byId.get(p.id).link)
  for(const id of data.related)assert.ok(byId.has(id),id)
  assert.ok(fs.existsSync(data.code))
  for(const m of content.matchAll(/\]\((\/[^)#]+)(?:#[^)]*)?\)/g)){
    assert.ok(fs.existsSync(m[1].startsWith('/labs/')?'docs/public'+m[1]:'docs'+m[1]+'.md'),m[1])
  }
  if(kind==='course'){
    assert.deepEqual([h(1),h(2),h(3)],[1,8,36]);assert.equal(formulas.length,48)
    assert.equal((html.match(/<details>/g)??[]).length,6)
    assert.equal((content.match(/<SmallLmProjectLab /g)??[]).length,2)
    const stripped=content.replace(/<SmallLmProjectLab mode="(?:materials|generation)" \/>\r?\n\r?\n/g,'').trim()
    assert.equal(stripped,old.content.replace(/^> 制作状态：[^\r\n]*(?:\r?\n)?/m,'').trim())
    assert.deepEqual(data.related.slice(3),old.data.related)
  } else {assert.deepEqual([h(1),h(2)],[1,7]);assert.equal(data.sources.length,3)}
  checked.push({path:file,bytes:raw.length,sha256:sha(raw),headings:[h(1),h(2),h(3)],
                formulas:formulas.length,commands:tokens.filter(t=>t.type==='fence'&&t.info==='powershell').length})
}
for(const item of JSON.parse(fs.readFileSync('research/small-lm-project-formal-v1/downloads.json'))){
  const b=fs.readFileSync('docs/public'+item.site);assert.equal(b.length,item.bytes);assert.equal(sha(b),item.sha256)
}
assert.ok(fs.readFileSync('README.md','utf8').includes('260 篇内容页'))
console.warn=oldWarn;assert.deepEqual(warnings,[])
const result={passed:true,scope:'formal content preservation, metadata, strict math and existing download bytes; browser/reader package checked separately',
              checked,candidate:{path:source,bytes:candidate.length,sha256:sha(candidate)},site_content:260,navigation:7,warnings}
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result,null,2))
