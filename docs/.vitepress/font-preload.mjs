// Keep the font's CSS and files; let the browser request the Latin subset when needed.
// VitePress alpha.16 otherwise preloads it unconditionally on every Chinese page.
export function deferInterFontPreload(html) {
  const end = html.indexOf('</head>')
  if (end < 0) return html
  const head = html.slice(0, end).replace(/<link\b[^>]*>/gi, tag => {
    const attrs = Object.fromEntries([...tag.matchAll(/\b([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g)]
      .map(([, name, double, single]) => [name.toLowerCase(), double ?? single]))
    return attrs.rel?.toLowerCase() === 'preload' && attrs.as?.toLowerCase() === 'font' &&
      /(?:^|\/)inter-roman-latin\.[\w-]+\.woff2(?:[?#].*)?$/.test(attrs.href ?? '') ? '' : tag
  })
  return head + html.slice(end)
}
