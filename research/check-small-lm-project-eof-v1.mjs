import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import {katex} from '@mdit/plugin-katex'
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs'
const file='docs/zh-cn/course/17-independent-research/small-language-model-project.md'
const base='research/small-lm-project-formal-v1/'
const sha=b=>crypto.createHash('sha256').update(b).digest('hex')
const before=fs.readFileSync(file)
assert.equal(sha(before),'76c384a4f81b04e144031880a8fef948613e7371073c68eeabbce956e95e5083')
assert.equal(before.subarray(-2).toString(),'\n\n')
const after=before.subarray(0,-1)
const md=new MarkdownIt({html:true}).use(katex,{throwOnError:true,trust:false,transformer:checkMathOutput})
const original=matter(before.toString('utf8')),fixed=matter(after.toString('utf8'))
assert.deepEqual(original.data,fixed.data)
const oldHtml=md.render(original.content),newHtml=md.render(fixed.content)
assert.equal(newHtml,oldHtml)
fs.writeFileSync(base+'course-before-eof.md',before,{flag:'wx'})
fs.writeFileSync(file,after)
const record={
  scope:'remove exactly one terminal LF after cached whitespace check; content and Markdown/KaTeX HTML unchanged',
  failed_check:'817082: git diff --cached --check exit 2; course line 487 new blank line at EOF',
  path:file,before:{bytes:before.length,sha256:sha(before)},
  after:{bytes:after.length,sha256:sha(after)},metadata_equal:true,
  rendered_html_identical:true,rendered_html_sha256:sha(newHtml),
  build_and_browser_binding:'Built and browser-checked source was before; terminal newline is the only subsequent product change. No full rebuild/browser rerun.'
}
fs.writeFileSync(base+'eof-correction-v1.json',JSON.stringify(record,null,2)+'\n',{flag:'wx'})
const prior=JSON.parse(fs.readFileSync('research/small-lm-project-formal-static-v1.json','utf8'))
prior.scope+='; v2 carries same validated content after exact terminal-LF correction and identical Markdown/KaTeX render'
prior.checked[0]={...prior.checked[0],bytes:after.length,sha256:sha(after)}
prior.eof_correction=base+'eof-correction-v1.json'
fs.writeFileSync('research/small-lm-project-formal-static-v2.json',JSON.stringify(prior,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(record,null,2))
