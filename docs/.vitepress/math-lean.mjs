// Vue 3.5.29 collects large groups of static elements before this runs.
// Smaller groups (including cells in tables) may still hold an entire
// KaTeX tree in a literal innerHTML property. Give those formulas the
// same static vnode representation, so VitePress can adopt the SSR span
// on first load and keep its complete markup for later navigation.
import { NodeTypes, CREATE_STATIC, createCallExpression } from '@vue/compiler-dom'

const displayLabel = '公式，较宽时可左右滚动'
const wrappers = [
  [['class', 'katex']],
  [['class', 'katex-display'], ['tabindex', '0'], ['role', 'group'], ['aria-label', displayLabel]]
]

function formulaMarkup(node) {
  if (node.tag !== 'span' || node.children.length) return
  const attrs = wrappers.find(list => node.props.length === list.length + 1 &&
    list.every(([key, value], i) => {
      const prop = node.props[i]
      return prop.type === NodeTypes.ATTRIBUTE && prop.name === key && prop.value?.content === value
    }))
  if (!attrs) return
  const html = node.props.at(-1)
  if (html.type !== NodeTypes.DIRECTIVE || html.name !== 'html' || html.arg ||
      html.modifiers?.length || html.exp?.type !== NodeTypes.SIMPLE_EXPRESSION) return
  const literal = html.exp.content
  if (!literal.startsWith('"<span ')) return
  let body
  try { body = JSON.parse(literal) } catch { return }
  const prefix = attrs.length === 1 ? '<span class="katex-mathml">' : '<span class="katex"><span class="katex-mathml">'
  if (!body.startsWith(prefix) || !body.endsWith('</span>')) return
  return '<span' + attrs.map(([k, v]) => ' ' + k + '="' + v + '"').join('') + '>' + body + '</span>'
}

function optimize(node, context) {
  if (node.type !== NodeTypes.ELEMENT || node.tagType !== 0) return
  const cache = node.codegenNode?.type === NodeTypes.JS_CACHE_EXPRESSION ? node.codegenNode : null
  const original = cache ? cache.value : node.codegenNode
  if (original?.type !== NodeTypes.VNODE_CALL || original.isBlock) return
  const markup = formulaMarkup(node)
  if (markup) {
    const call = createCallExpression(context.helper(CREATE_STATIC), [JSON.stringify(markup), '1'])
    if (cache) cache.value = call
    else node.codegenNode = call
    return
  }
  for (const child of node.children) optimize(child, context)
}

export function cacheMathSpans(node, context) {
  if (node.type !== NodeTypes.ROOT || context.ssr || !context.filename?.endsWith('.md')) return
  const groupStatic = context.transformHoist
  if (!groupStatic) return
  context.transformHoist = (children, ctx, parent) => {
    groupStatic(children, ctx, parent)
    if (ctx.scopes.vSlot || ctx.scopes.vFor) return
    const array = parent.codegenNode?.children?.type === NodeTypes.JS_CACHE_EXPRESSION
    for (const child of children) {
      if (array || child.codegenNode?.type === NodeTypes.JS_CACHE_EXPRESSION) optimize(child, ctx)
    }
  }
}
