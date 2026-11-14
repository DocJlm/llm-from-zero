import { test } from 'node:test'
import assert from 'node:assert/strict'
import MarkdownIt from 'markdown-it'
import { katex } from '@mdit/plugin-katex'
import { compile } from '@vue/compiler-dom'
import { compileTemplate } from '@vue/compiler-sfc'
import { createSSRApp } from 'vue'
import { renderToString } from '@vue/server-renderer'
import { createRequire } from 'node:module'
import { checkMathOutput, useStaticMath } from '../docs/.vitepress/math-output.mjs'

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

test('static page formulas render the same MathML and visible HTML as the search input', async () => {
  const require = createRequire(import.meta.url)
  const md = markdown().use(useStaticMath)
  for (const source of ['$A_{{\\rm ORM},t}$', '$x<y$', '$$\n\\frac{a+b}{c}\n$$', '$$\n\\begin{matrix}1&2\\\\3&4\\end{matrix}\n$$']) {
    const expected = md.render(source, {})
    const literal = md.render(source, {realPath:'example.md'})
    assert.match(literal, /v-html=/)
    assert.doesNotMatch(literal, /<math\b/)
    assert.match(expected, /<math\b/)
    const outputs = []
    for (const template of [expected, literal]) {
      const { code, errors } = compileTemplate({ source: template, id:'example', filename:'example.vue',
        ssr:true, ssrCssVars:[], compilerOptions:{mode:'function'} })
      assert.deepEqual(errors, [])
      outputs.push(await renderToString(createSSRApp({ ssrRender:new Function('require',code)(require) })))
    }
    // Vue condenses whitespace in the old annotation text. KaTeX keeps the
    // display equation's trailing newline. Compare the same TeX whitespace.
    const normalizeAnnotation = html => html.replace(/(<annotation\b[^>]*>)([^<]*)(<\/annotation>)/g,
      (_, start, tex, end) => start + tex.replace(/\s+/g, ' ').trimEnd() + end)
    assert.equal(normalizeAnnotation(outputs[1]), normalizeAnnotation(outputs[0]))
  }
})
