import { identifyDownload } from './lab-downloads.mjs'

// File names are hints only. A digest can have several destinations and more than one ZIP.
export function lookupMaterial(downloads, media, value, filename = '') {
  const known = identifyDownload(downloads, value, filename)
  if (known.kind !== 'unknown') return known
  const entry = media.index[known.hash]
  if (!entry) return known

  const groups = new Map()
  for (const path of entry.paths) {
    const prefix = media.prefixes.find(key => path.startsWith(key))
    const guide = media.routes[prefix]
    if (!guide) throw Error('Missing guide: ' + path)
    if (!groups.has(prefix)) groups.set(prefix, { ...guide, paths: [] })
    groups.get(prefix).paths.push(path)
  }
  const packages = (entry.archives || []).map(hash => {
    const pkg = downloads.find(item => item.hash === hash)
    if (!pkg) throw Error('Missing package for material')
    return { name: pkg.name, link: pkg.lesson.link, hash }
  })
  return {
    kind: 'media', hash: known.hash, bytes: entry.bytes,
    count: entry.paths.length, groups: [...groups.values()], packages,
    detail: media.descriptions[known.hash],
    renamed: Boolean(filename && !entry.paths.some(path => path.split('/').at(-1) === filename))
  }
}
