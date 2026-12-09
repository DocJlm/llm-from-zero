// Keep validation identical in the catalog build and in a directly opened chapter.
export function readerSources(sources, id) {
  if (!Array.isArray(sources) || !sources.length) throw new Error('Missing sources in ' + id)
  const seen = new Set()
  return sources.map((source, index) => {
    const { title, url, version } = source || {}
    const fail = () => { throw new Error('Invalid source ' + (index + 1) + ' in ' + id) }
    if (typeof title !== 'string' || !title.trim() || typeof url !== 'string' ||
        !/^https?:\/\/[^/]/.test(url) || /[\s\\\u0000-\u001f\u007f]/.test(url) || seen.has(url)) fail()
    let parsed
    try { parsed = new URL(url) } catch { fail() }
    if (!parsed.hostname || parsed.username || parsed.password) fail()
    seen.add(url)
    let label = version instanceof Date ? version.toISOString() : version
    if (Number.isFinite(label)) label = String(label)
    if (typeof label !== 'string' || !label.trim()) fail()
    const host = parsed.hostname + (parsed.protocol === 'http:' ? ' · HTTP' : '')
    return { title: title.trim(), url, host, version: label.trim().replace(/T00:00:00\.000Z$/, '') }
  })
}

export function findSources(entries, query) {
  const term = query.trim().toLowerCase()
  if (!term) return entries
  return entries.filter(entry =>
    [entry.title, entry.version, entry.url].some(value => value.toLowerCase().includes(term))
  )
}
