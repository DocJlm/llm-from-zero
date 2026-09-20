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
