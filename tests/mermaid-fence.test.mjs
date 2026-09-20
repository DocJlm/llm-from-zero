import assert from 'node:assert/strict'
import test from 'node:test'
import MarkdownIt from 'markdown-it'
import { baseParse } from '@vue/compiler-dom'
import { mermaidFences } from '../docs/.vitepress/mermaid-fence.mjs'

test('diagram labels survive Markdown and Vue parsing as literal text', () => {
  const md = new MarkdownIt().use(mermaidFences)
  const source = 'flowchart LR\n A["<样本> & \'输入\' {{ expression }}"] --> B["结果"]\n'
  const html = md.render('```mermaid\n' + source + '```')
  const ast = baseParse(html)
  assert.equal(ast.children[0].tag, 'MermaidDiagram')
  assert.equal(ast.children[0].props[0].name, 'source')
  assert.equal(ast.children[0].props[0].value.content, source)
  assert.equal(ast.children[0].props[0].type, 6) // Static attribute, never a Vue expression.
})

test('ordinary fences retain their existing renderer and escaping', () => {
  const before = new MarkdownIt()
  const after = new MarkdownIt().use(mermaidFences)
  const code = '```python\nprint("<模型>")\n```\n'
  assert.equal(after.render(code), before.render(code))
})
