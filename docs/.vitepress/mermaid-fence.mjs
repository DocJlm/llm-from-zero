// Preserve ordinary code fences; diagram definitions remain available as text.
export function mermaidFences(md) {
  const previous = md.renderer.rules.fence
  md.renderer.rules.fence = (tokens, index, options, env, self) => {
    if (tokens[index].info.trim() !== 'mermaid') {
      return previous(tokens, index, options, env, self)
    }
    const source = md.utils.escapeHtml(tokens[index].content).replace(/\n/g, '&#10;')
    return `<MermaidDiagram source="${source}" />\n`
  }
}
