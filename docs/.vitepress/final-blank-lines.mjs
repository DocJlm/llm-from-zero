// VitePress trims code before highlighting. For a plain-text block closed after
// a blank line, keep all its final LFs (including that line's delimiter).
export function markFinalBlankLines(md) {
  const fence = md.renderer.rules.fence
  md.renderer.rules.fence = (tokens, index, options, env, self) => {
    const token = tokens[index]
    const info = token.info
    const ending = info.trim() === 'text' && token.content.match(/\n{2,}$/)
    if (!ending) return fence(tokens, index, options, env, self)
    // Pass only the length through the language metadata. Each render can have
    // many highlights in flight, so the count must stay with this block.
    token.info = 'text book-final-lf=' + ending[0].length
    try {
      return fence(tokens, index, options, env, self)
    } finally {
      token.info = info
    }
  }
}

export const restoreFinalBlankLines = {
  name: 'book:final-blank-lines',
  code(node) {
    if (this.options.lang !== 'text') return
    const marker = /^book-final-lf=(\d{1,3})$/.exec(this.options.meta?.__raw ?? '')
    if (!marker) return
    // VitePress collapses adjacent newlines in the cloned HTML before copying.
    // An empty span between LFs preserves the text without adding spaces.
    for (let i = 0; i < Number(marker[1]); i++) {
      node.children.push({ type: 'text', value: '\n' })
      node.children.push({ type: 'element', tagName: 'span', properties: {}, children: [] })
    }
  }
}
