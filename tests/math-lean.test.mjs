import { test } from 'node:test'
import assert from 'node:assert/strict'
import { compileTemplate } from '@vue/compiler-sfc'
import MarkdownIt from 'markdown-it'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput, useStaticMath } from '../docs/.vitepress/math-output.mjs'
import { cacheMathSpans } from '../docs/.vitepress/math-lean.mjs'

const md = new MarkdownIt({ html: true })
  .use(katex, { throwOnError: true, trust: false, transformer: checkMathOutput })
  .use(useStaticMath)

function compile(html, { ssr = false, filename = 'lesson.md', optimize = true } = {}) {
  const { code, errors } = compileTemplate({
    filename, id: 'test', ssr, ssrCssVars: [], source: '<div>' + html + '</div>',
    compilerOptions: { nodeTransforms: optimize ? [cacheMathSpans] : [] }
  })
  assert.deepEqual(errors, [])
  return code
}

const rendered = source => md.render(source, { realPath: 'lesson.md' })

test('short math runs adopt one root per formula and keep the full markup for navigation', () => {
  for (const [source, count] of [
    ['x $x$ and $y$', 2],
    ['$$\n\\frac{a+b}{c}\n$$', 1],
    ['| a | b |\n|---|---|\n| $x$ | $y$ |', 2],
    ['<details>\n<summary>answer</summary>\n\n$A_{{i},t}$\n\n</details>', 1],
    ['x $x$\n\n<Extra/>', 1]
  ]) {
    const html = rendered(source)
    const code = compile(html)
    const literals = [...code.matchAll(/_createStaticVNode\((".*?"), 1\)/g)].map(m => JSON.parse(m[1]))
    assert.equal(literals.length, count)
    assert.doesNotMatch(code, /innerHTML:/)
    for (const literal of literals) {
      assert.ok(md.render(source).replaceAll('<span v-pre ', '<span ').includes(literal))
    }
    assert.equal(compile(html, { ssr: true }), compile(html, { ssr: true, optimize: false }))
  }
})

test('preserve Vue grouping of long runs, unrelated Vue files and dynamic or extra attributes', () => {
  const group = rendered('a $a$ b $b$ c $c$ d $d$ e $e$ f $f$')
  assert.equal(compile(group), compile(group, { optimize: false }))
  const span = rendered('a $x$')
  assert.equal(compile(span, { filename: 'lesson.vue' }), compile(span, { filename: 'lesson.vue', optimize: false }))
  for (const source of [
    span.replace('class="katex"', 'class="katex" data-test="keep"'),
    span.replace('class="katex"', 'class="other"'),
    '<span class="katex" v-html="value"></span>',
    '<span class="katex" v-html="&quot;&lt;span&gt;other&lt;/span&gt;&quot;"></span>',
    '<Extra>' + span + '</Extra>'
  ]) assert.equal(compile(source), compile(source, { optimize: false }))
})
