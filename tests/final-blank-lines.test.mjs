import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { decodeHTML } from 'entities'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'

const root = resolve('docs')
const md = await createMarkdownRenderer(root, config.markdown, config.base)
const render = async (code, lang = 'text') => {
  // The synchronous renderer skips the asynchronous Shiki highlighter.
  const html = await md.renderAsync('~~~' + lang + '\n' + code + '~~~\n', {
    path:resolve(root,'zh-cn/index.md'),relativePath:'zh-cn/index.md'
  })
  assert.match(html, /<button title="复制代码" class="copy">/)
  const span = html.match(/<code>([\s\S]*?)<\/code>/)[1]
  const text = s => decodeHTML(s.replace(/<[^>]*>/g,''))
  return { shown:text(span), clipboard:text(span.replace(/\n+/g,'\n')), html }
}

test('retain intentional empty lines in plain text when highlighting and copying', async () => {
  const values = ['<think>\n\n</think>\n\n', 'data: [DONE]\n\n', '换行\n\n\n', 'a\n\nb\n\n', '<em>&</em>\n\n']
  const results = await Promise.all(values.map(text=>render(text)))
  for(const [i, result] of results.entries()) {
    assert.equal(result.shown,values[i])
    assert.equal(result.clipboard,values[i])
    assert.doesNotMatch(result.html,/<em>|book-final-lf/)
  }
})

test('ordinary terminal delimiters and other languages keep VitePress behavior',async () => {
  for(const [source,lang,expected] of [
    ['abc\n','text','abc'], ['a\n\nb\n','text','a\n\nb'], ['print(1)\n\n','python','print(1)']
  ]){
    const result=await render(source,lang)
    assert.equal(result.shown,expected)
    assert.equal(result.clipboard,expected)
  }
})

test('the saved assistant prefix and the final SSE event survive the actual article fences',async () => {
  const prefix = '<|im_start|>assistant\n<think>\n\n</think>\n\n'
  const prompt = readFileSync('labs/91-grounded-answers/results/reference-v1/prompts/R01.txt','utf8')
  assert.ok(prompt.endsWith(prefix))
  for(const [path,needle] of [
    ['models/qwen3','<|im_start|>assistant'],
    ['course/15-applications/retrieval-grounded-answers','<|im_start|>assistant'],
    ['course/13-inference-deployment/model-service',': keep-alive']
  ]){
    const article=readFileSync(resolve(root,'zh-cn',path+'.md'),'utf8').replace(/\r\n/g,'\n')
    const samples=[...article.matchAll(/^~~~text\n([\s\S]*?)^~~~$|^\x60{3}text\n([\s\S]*?)^\x60{3}$/gm)]
      .map(m=>m[1]??m[2]).filter(s=>s.startsWith(needle))
    assert.equal(samples.length,1,path)
    const text=samples[0]
    if(needle.startsWith(':'))assert.ok(text.endsWith('data: [DONE]\n\n'))
    else assert.equal(text,prefix)
    const result=await render(text)
    assert.equal(result.shown,text)
    assert.equal(result.clipboard,text)
  }
})
