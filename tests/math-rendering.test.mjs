import { test } from 'node:test'
import assert from 'node:assert/strict'
import MarkdownIt from 'markdown-it'
import { katex } from '@mdit/plugin-katex'
import { compile } from '@vue/compiler-dom'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const markdown = () => new MarkdownIt().use(katex, {
  throwOnError: true, trust: false, transformer: checkMathOutput
})

test('display math retains MathML and supports keyboard scrolling; inline math stays inline', () => {
  const md = markdown()
  const block = md.render('$$\nP=2Vd+L(12d^2+13d)+2d\n$$')
  assert.match(block, /tabindex="0" role="group"/)
  assert.match(block, /<math xmlns=/)
  const inline = md.render('参数 $d$。')
  assert.doesNotMatch(inline, /tabindex/)
  assert.match(inline, /class="katex"/)
})

test('an invalid formula fails rendering instead of publishing a katex-error box', t => {
  t.mock.method(console, 'error', () => {})
  assert.throws(() => markdown().render('$$\n\\nonexistentCommandForTest{x}\n$$'), /公式渲染失败/)
  // Text containing the class name is not an actual error element.
  assert.doesNotThrow(() => markdown().render('$\\text{katex-error}$'))
})

test('TeX nested braces in MathML are literal content when compiled by Vue', () => {
  for (const source of ['$A_{{\\rm ORM},t}$', '$$\nA_{{\\rm ORM},t}\n$$']) {
    const html = markdown().render(source)
    assert.match(html, /<annotation[^>]*>A_\{\{/)
    const compiled = compile(`<div>${html}</div>`)
    assert.doesNotMatch(compiled.code, /_toDisplayString/)
    assert.match(compiled.code, /ORM/)
  }
})
