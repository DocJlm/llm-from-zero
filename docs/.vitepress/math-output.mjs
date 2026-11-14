// KaTeX's Markdown plugin catches parse errors, so enforce failure here.
export function checkMathOutput(html, displayMode) {
  if (/\bclass=(["'])[^"']*\bkatex-error\b[^"']*\1/.test(html)) {
    throw new Error('公式渲染失败：请修正前面的 KaTeX 错误后重新构建。')
  }
  // MathML annotations retain TeX braces. Vue must not parse them as {{ expressions }}.
  html = html.replace(/<span\b/, '<span v-pre')
  if (!displayMode) return html
  return html.replace(/class=(["'])(katex-display(?: [^"']*)?)\1/,
    '$& tabindex="0" role="group" aria-label="公式，较宽时可左右滚动"')
}

// KaTeX has already produced the complete, trusted-off HTML/MathML subtree.
// When compiling a Vue page, keep that subtree as one literal per formula.
// The local search renderer still receives ordinary markup to extract text from.
export function useStaticMath(md) {
  for (const type of ['math_inline', 'math_block']) {
    const render = md.renderer.rules[type]
    md.renderer.rules[type] = (tokens, index, options, env, renderer) => {
      const html = render(tokens, index, options, env, renderer)
      if (!env.realPath) return html
      const open = html.indexOf('<span v-pre ')
      const innerStart = html.indexOf('>', open) + 1
      const innerEnd = html.lastIndexOf('</span>')
      if (open < 0 || innerEnd < innerStart) throw new Error('Unexpected KaTeX wrapper')
      const literal = md.utils.escapeHtml(JSON.stringify(html.slice(innerStart, innerEnd)))
      return html.slice(0, innerStart - 1).replace('<span v-pre ', '<span ') +
        ' v-html="' + literal + '">' + html.slice(innerEnd)
    }
  }
}
