// Local search and the page outline need one copy of each expression.
// Format it after VitePress has generated the existing anchor from the original TeX.
const indexPass = Symbol('reading index')
export const isSearchRender = env => Boolean(env?.[indexPass])

const spoken = new Map([
  ['\\sqrt{128}', '128 的平方根'],
  ['\\ln3', 'ln 3'],
  ['\\ln6', 'ln 6'],
  ['\\Delta=(\\log2)/2', 'Δ = (log 2)/2'],
  ['L(a)=\\tfrac12(2a-1)^2', 'L(a) = (2a − 1)²/2'],
  ['U\\ne0,V=0', 'U ≠ 0, V = 0'],
  ['r_+=3,r_-=1', 'r₊ = 3, r₋ = 1']
])

function formulaText(token) {
  const tex = token.content.trim()
  return spoken.get(tex) ?? tex.replace(/\s+/g, ' ')
}

export function headingLabel(tokens, anchorIndex) {
  const title = tokens.slice(0, anchorIndex)
  if (!title.some(t => t.type === 'math_inline')) return
  return title.map(t => {
    if (t.type === 'math_inline') return formulaText(t)
    if (t.type === 'text' || t.type === 'code_inline') return t.content
    return ''
  }).join('').trim()
}

export function searchHeadingMath(md) {
  const inline = md.renderer.rules.math_inline
  if (!inline) throw Error('Install the math renderer before searchHeadingMath')
  md.renderer.rules.math_inline = (tokens, i, options, env, renderer) => {
    if (tokens.some(t =>
      t.type === 'link_open' && t.attrGet('class')?.split(/\s+/).includes('header-anchor'))) {
      // Search titles go through v-html. Never emit raw formula markup here.
      const label = md.utils.escapeHtml(formulaText(tokens[i]))
      if (env?.[indexPass]) return label
      // VitePress serializes textContent of heading children, skipping ignore-header.
      // Keep the visible, accessible MathML. Only the outline reads the hidden alias.
      const math = inline(tokens, i, options, env, renderer)
      return `<span class="ignore-header">${math}</span><span hidden aria-hidden="true" v-pre>${label}</span>`
    }
    return inline(tokens, i, options, env, renderer)
  }
}

export async function renderForSearch(source, env, md) {
  env[indexPass] = true
  try {
    const html = await md.renderAsync(source, env)
    if (env.frontmatter?.search === false) return ''
    if (env.frontmatter?.id !== 'navigation-home') return html
    // LearningHome renders the visible heading in Vue. Its anchor is home-title.
    const { title, description } = env.frontmatter
    return md.renderAsync('# ' + title + ' {#home-title}\n\n' + description, env)
  } finally {
    delete env[indexPass]
  }
}
